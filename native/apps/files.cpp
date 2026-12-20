#include "ui.hpp"
#include <sstream>
using Paths = vector<string>;
GSettings *prefs;
const char *display() { return gdk_display_get_name(gdk_display_get_default()); }
void service(const char *method, GVariant *args, const char *interface = "org.xfce.FileManager") {
    GError *e = nullptr;
    auto bus = g_bus_get_sync(G_BUS_TYPE_SESSION, nullptr, &e);
    if (failed(e)) {
        g_variant_unref(args);
        return;
    }
    g_dbus_connection_call(
        bus, "org.xfce.FileManager", "/org/xfce/FileManager", interface, method, args, nullptr,
        G_DBUS_CALL_FLAGS_NONE, -1, nullptr,
        +[](GObject *bus, GAsyncResult *result, gpointer) {
            GError *e = nullptr;
            auto reply = g_dbus_connection_call_finish(G_DBUS_CONNECTION(bus), result, &e);
            if (reply)
                g_variant_unref(reply);
            failed(e);
        },
        nullptr);
    g_object_unref(bus);
}
vector<const char *> pointers(const Paths &files) {
    vector<const char *> out;
    for (auto &f : files)
        out.push_back(f.c_str());
    out.push_back(nullptr);
    return out;
}
void transfer(const Paths &files, string target, bool move) {
    if (files.empty())
        return;
    service(move ? "MoveInto" : "CopyInto",
            g_variant_new("(s^assss)", "/", pointers(files).data(), target.c_str(), display(), ""));
}
string fold(const string &s) { return take(g_utf8_casefold(s.c_str(), -1)); }
enum Column { Name, Size, Modified, Uri, Folder, Hidden, Key, Bytes, Time, Icon, Origin };
struct Browser {
    W page, tree, loc, query;
    GtkListStore *store;
    GtkTreeModel *filtered;
    string uri, needle;
    Paths history;
    GCancellable *cancel = nullptr;
    GFileMonitor *monitor = nullptr;
    guint timer = 0;
    ~Browser() {
        stop();
        g_object_unref(filtered);
        g_object_unref(store);
    }
    void stop() {
        if (cancel)
            g_cancellable_cancel(cancel);
        g_clear_object(&cancel);
        g_clear_object(&monitor);
        if (timer)
            g_source_remove(timer);
        timer = 0;
    }
    string value(GtkTreeIter &iter, int col) {
        char *v = nullptr;
        gtk_tree_model_get(filtered, &iter, col, &v, -1);
        return take(v);
    }
    Paths selected(int col = Uri) {
        Paths result;
        auto selection = gtk_tree_view_get_selection(GTK_TREE_VIEW(tree));
        auto rows = gtk_tree_selection_get_selected_rows(selection, nullptr);
        for (auto p = rows; p; p = p->next) {
            GtkTreeIter iter;
            if (gtk_tree_model_get_iter(filtered, &iter, static_cast<GtkTreePath *>(p->data)))
                result.push_back(value(iter, col));
        }
        g_list_free_full(rows, reinterpret_cast<GDestroyNotify>(gtk_tree_path_free));
        return result;
    }
    void count() {
        if (page == current())
            say(std::to_string(gtk_tree_model_iter_n_children(filtered, nullptr)) + " items • " + uri);
    }
    void insert(GFile *dir, GFileInfo *info) {
        auto child = g_file_get_child(dir, g_file_info_get_name(info));
        auto path = take(g_file_get_uri(child));
        g_object_unref(child);
        auto name = g_file_info_get_display_name(info);
        auto size = g_file_info_get_size(info);
        bool folder = g_file_info_get_file_type(info) == G_FILE_TYPE_DIRECTORY;
        auto date = g_file_info_get_modification_date_time(info);
        auto stamp = date ? take(g_date_time_format(date, "%Y-%m-%d %H:%M")) : "";
        if (date)
            g_date_time_unref(date);
        gtk_list_store_insert_with_values(
            store, nullptr, -1, Name, name, Size, folder ? "" : take(g_format_size(size)).c_str(),
            Modified, stamp.c_str(), Uri, path.c_str(), Folder, folder, Hidden,
            g_file_info_get_is_hidden(info), Key, fold(name).c_str(), Bytes, size, Time,
            g_file_info_get_attribute_uint64(info, "time::modified"), Icon, g_file_info_get_icon(info),
            Origin, g_file_info_get_attribute_byte_string(info, "trash::orig-path"), -1);
    }
    void visit(string path, bool remember = true, bool mount = true) {
        stop();
        cancel = g_cancellable_new();
        auto dir = g_file_new_for_commandline_arg(path.c_str());
        auto next = take(g_file_get_uri(dir));
        if (remember && !uri.empty() && uri != next)
            history.push_back(uri);
        if (next != uri)
            set(query, "");
        uri = next;
        set(loc, take(g_file_get_parse_name(dir)));
        gtk_notebook_set_tab_label_text(GTK_NOTEBOOK(tabs), page,
                                        take(g_file_get_basename(dir)).c_str());
        gtk_list_store_clear(store);
        say("Loading…");
        auto task = g_task_new(
            dir, cancel,
            +[](GObject *source, GAsyncResult *result, gpointer data) {
                auto t = G_TASK(result);
                if (g_cancellable_is_cancelled(g_task_get_cancellable(t)))
                    return;
                auto b = static_cast<Browser *>(data);
                auto dir = G_FILE(source);
                GError *e = nullptr;
                auto list = static_cast<GPtrArray *>(g_task_propagate_pointer(t, &e));
                if (g_error_matches(e, G_IO_ERROR, G_IO_ERROR_NOT_MOUNTED) && g_task_get_task_data(t)) {
                    g_error_free(e);
                    auto op = gtk_mount_operation_new(GTK_WINDOW(window));
                    g_file_mount_enclosing_volume(
                        dir, G_MOUNT_MOUNT_NONE, op, b->cancel,
                        +[](GObject *obj, GAsyncResult *res, gpointer ref) {
                            auto t = G_TASK(ref);
                            auto b =
                                static_cast<Browser *>(g_async_result_get_user_data(G_ASYNC_RESULT(t)));
                            GError *e = nullptr;
                            g_file_mount_enclosing_volume_finish(G_FILE(obj), res, &e);
                            if (!g_cancellable_is_cancelled(g_task_get_cancellable(t)) &&
                                (!e || g_error_matches(e, G_IO_ERROR, G_IO_ERROR_ALREADY_MOUNTED)))
                                b->visit(b->uri, false, false);
                            else if (e)
                                say(e->message);
                            g_clear_error(&e);
                            g_object_unref(t);
                        },
                        g_object_ref(t));
                    g_object_unref(op);
                    return;
                }
                if (failed(e))
                    return;
                auto sortable = GTK_TREE_SORTABLE(b->store);
                int column;
                GtkSortType order;
                gtk_tree_sortable_get_sort_column_id(sortable, &column, &order);
                gtk_tree_sortable_set_sort_column_id(sortable, GTK_TREE_SORTABLE_UNSORTED_SORT_COLUMN_ID,
                                                     GTK_SORT_ASCENDING);
                for (guint i = 0; i < list->len; i++)
                    b->insert(dir, G_FILE_INFO(list->pdata[i]));
                g_ptr_array_unref(list);
                gtk_tree_sortable_set_sort_column_id(sortable, column, order);
                b->count();
                b->monitor = g_file_monitor_directory(dir, G_FILE_MONITOR_NONE, b->cancel, nullptr);
                if (b->monitor)
                    g_signal_connect(
                        b->monitor, "changed",
                        G_CALLBACK(+[](GFileMonitor *, GFile *, GFile *, GFileMonitorEvent, Browser *b) {
                            if (!b->timer)
                                b->timer = g_timeout_add(
                                    300,
                                    +[](gpointer data) -> gboolean {
                                        auto b = static_cast<Browser *>(data);
                                        b->timer = 0;
                                        b->visit(b->uri, false);
                                        return false;
                                    },
                                    b);
                        }),
                        b);
            },
            this);
        g_task_set_task_data(task, GINT_TO_POINTER(mount), nullptr);
        g_task_run_in_thread(
            task, +[](GTask *task, gpointer source, gpointer, GCancellable *cancel) {
                GError *e = nullptr;
                auto stream = g_file_enumerate_children(G_FILE(source),
                                                        "standard::*,time::modified,trash::orig-path",
                                                        G_FILE_QUERY_INFO_NONE, cancel, &e);
                auto files = g_ptr_array_new_with_free_func(g_object_unref);
                if (stream) {
                    while (auto info = g_file_enumerator_next_file(stream, cancel, &e))
                        g_ptr_array_add(files, info);
                    g_object_unref(stream);
                }
                if (e) {
                    g_ptr_array_unref(files);
                    g_task_return_error(task, e);
                } else
                    g_task_return_pointer(task, files,
                                          reinterpret_cast<GDestroyNotify>(g_ptr_array_unref));
            });
        g_object_unref(task);
        g_object_unref(dir);
    }
    void activate(GtkTreePath *p) {
        GtkTreeIter i;
        if (!gtk_tree_model_get_iter(filtered, &i, p))
            return;
        gboolean folder;
        gtk_tree_model_get(filtered, &i, Folder, &folder, -1);
        auto path = value(i, Uri);
        if (folder)
            visit(path);
        else {
            GError *e = nullptr;
            g_app_info_launch_default_for_uri(path.c_str(), nullptr, &e);
            failed(e);
        }
    }
    void copy(bool cut) {
        auto paths = selected();
        if (paths.empty())
            return;
        struct Clip {
            Paths files;
            bool cut;
        };
        static GtkTargetEntry types[] = {{const_cast<char *>("x-special/gnome-copied-files"), 0, 0},
                                         {const_cast<char *>("text/uri-list"), 0, 1}};
        gtk_clipboard_set_with_data(
            gtk_clipboard_get(GDK_SELECTION_CLIPBOARD), types, 2,
            +[](GtkClipboard *, GtkSelectionData *data, guint type, gpointer ptr) {
                auto c = static_cast<Clip *>(ptr);
                if (type) {
                    vector<char *> uris;
                    for (auto &p : c->files)
                        uris.push_back(p.data());
                    uris.push_back(nullptr);
                    gtk_selection_data_set_uris(data, uris.data());
                } else {
                    string msg = c->cut ? "cut" : "copy";
                    for (auto &path : c->files)
                        msg += "\n" + path;
                    gtk_selection_data_set(data, gtk_selection_data_get_target(data), 8,
                                           reinterpret_cast<const guchar *>(msg.data()), msg.size());
                }
            },
            +[](GtkClipboard *, gpointer p) { delete static_cast<Clip *>(p); }, new Clip{paths, cut});
    }
    void paste() {
        auto clip = gtk_clipboard_get(GDK_SELECTION_CLIPBOARD);
        auto data = gtk_clipboard_wait_for_contents(
            clip, gdk_atom_intern_static_string("x-special/gnome-copied-files"));
        Paths paths;
        bool cut = false;
        if (data) {
            int len = 0;
            auto bytes = gtk_selection_data_get_data_with_length(data, &len);
            if (len > 0) {
                std::istringstream in(string(reinterpret_cast<const char *>(bytes), len));
                string line;
                std::getline(in, line);
                cut = line == "cut";
                while (std::getline(in, line))
                    if (!line.empty())
                        paths.push_back(line);
            }
            gtk_selection_data_free(data);
        } else if (auto list = gtk_clipboard_wait_for_uris(clip)) {
            for (int i = 0; list[i]; i++)
                paths.push_back(list[i]);
            g_strfreev(list);
        }
        if (!paths.empty() && (!cut || ask("Move " + std::to_string(paths.size()) + " items here?")))
            transfer(paths, uri, cut);
    }
};
Browser *active() { return static_cast<Browser *>(g_object_get_data(G_OBJECT(current()), "browser")); }
void tab(string path) {
    auto b = new Browser{};
    b->page = box(true);
    g_object_set_data_full(
        G_OBJECT(b->page), "browser", b, +[](gpointer p) { delete static_cast<Browser *>(p); });
    W row = add(b->page, box());
    b->loc = entry(row, "Path or network URL");
    b->query = entry(row, "Filter");
    W layout = add(b->page, box(), true);
    W places = add(layout, gtk_places_sidebar_new());
    gtk_places_sidebar_set_show_trash(GTK_PLACES_SIDEBAR(places), true);
    gtk_places_sidebar_set_show_recent(GTK_PLACES_SIDEBAR(places), false);
    g_signal_connect(places, "open-location",
                     G_CALLBACK(+[](GtkPlacesSidebar *, GFile *f, GtkPlacesOpenFlags, Browser *b) {
                         b->visit(take(g_file_get_uri(f)));
                     }),
                     b);
    b->store = gtk_list_store_new(11, G_TYPE_STRING, G_TYPE_STRING, G_TYPE_STRING, G_TYPE_STRING,
                                  G_TYPE_BOOLEAN, G_TYPE_BOOLEAN, G_TYPE_STRING, G_TYPE_INT64,
                                  G_TYPE_UINT64, G_TYPE_ICON, G_TYPE_STRING);
    auto sortable = GTK_TREE_SORTABLE(b->store);
    gtk_tree_sortable_set_sort_func(
        sortable, Name,
        +[](GtkTreeModel *m, GtkTreeIter *a, GtkTreeIter *b, gpointer) -> int {
            gboolean x, y;
            char *s;
            char *t;
            gtk_tree_model_get(m, a, Folder, &x, Key, &s, -1);
            gtk_tree_model_get(m, b, Folder, &y, Key, &t, -1);
            int result = x == y ? g_utf8_collate(s, t) : y - x;
            g_free(s);
            g_free(t);
            return result;
        },
        nullptr, nullptr);
    gtk_tree_sortable_set_sort_column_id(sortable, Name, GTK_SORT_ASCENDING);
    b->filtered = gtk_tree_model_filter_new(GTK_TREE_MODEL(b->store), nullptr);
    gtk_tree_model_filter_set_visible_func(
        GTK_TREE_MODEL_FILTER(b->filtered),
        +[](GtkTreeModel *m, GtkTreeIter *i, gpointer data) -> gboolean {
            auto b = static_cast<Browser *>(data);
            gboolean hidden;
            char *key;
            gtk_tree_model_get(m, i, Hidden, &hidden, Key, &key, -1);
            bool ok = (!hidden || g_settings_get_boolean(prefs, "show-hidden")) &&
                      strstr(key, b->needle.c_str());
            g_free(key);
            return ok;
        },
        b, nullptr);
    b->tree = gtk_tree_view_new_with_model(b->filtered);
    auto tree = GTK_TREE_VIEW(b->tree);
    g_settings_bind(prefs, "single-click", tree, "activate-on-single-click", G_SETTINGS_BIND_GET);
    gtk_tree_selection_set_mode(gtk_tree_view_get_selection(tree), GTK_SELECTION_MULTIPLE);
    for (int i = 0; i < 3; i++) {
        auto c = gtk_tree_view_column_new();
        gtk_tree_view_column_set_title(c, i == 0 ? "Name" : i == 1 ? "Size" : "Modified");
        if (!i) {
            auto icon = gtk_cell_renderer_pixbuf_new();
            gtk_tree_view_column_pack_start(c, icon, false);
            gtk_tree_view_column_add_attribute(c, icon, "gicon", Icon);
            gtk_tree_view_column_set_expand(c, true);
        }
        auto r = gtk_cell_renderer_text_new();
        gtk_tree_view_column_pack_start(c, r, true);
        gtk_tree_view_column_add_attribute(c, r, "text", i);
        gtk_tree_view_append_column(tree, c);
        int sort = i == 0 ? Name : i == 1 ? Bytes : Time;
        gtk_tree_view_column_set_clickable(c, true);
        g_signal_connect(c, "clicked", G_CALLBACK(+[](GtkTreeViewColumn *, gpointer p) {
                             auto sortable = GTK_TREE_SORTABLE(active()->store);
                             int col;
                             GtkSortType order;
                             gtk_tree_sortable_get_sort_column_id(sortable, &col, &order);
                             gtk_tree_sortable_set_sort_column_id(sortable, GPOINTER_TO_INT(p),
                                                                  col == GPOINTER_TO_INT(p) &&
                                                                          order == GTK_SORT_ASCENDING
                                                                      ? GTK_SORT_DESCENDING
                                                                      : GTK_SORT_ASCENDING);
                         }),
                         GINT_TO_POINTER(sort));
    }
    add(layout, scroll(b->tree), true);
    g_signal_connect(tree, "row-activated",
                     G_CALLBACK(+[](GtkTreeView *, GtkTreePath *p, GtkTreeViewColumn *, Browser *b) {
                         b->activate(p);
                     }),
                     b);
    on(b->query, "changed", [b] {
        b->needle = fold(text(b->query));
        gtk_tree_model_filter_refilter(GTK_TREE_MODEL_FILTER(b->filtered));
        b->count();
    });
    on(b->loc, "activate", [b] {
        auto path = text(b->loc);
        if (path == "~" || path.rfind("~/", 0) == 0)
            path = g_get_home_dir() + path.substr(1);
        if (!g_path_is_absolute(path.c_str()) && !g_uri_peek_scheme(path.c_str())) {
            auto f = g_file_new_for_uri(b->uri.c_str());
            auto child = g_file_resolve_relative_path(f, path.c_str());
            path = take(g_file_get_uri(child));
            g_object_unref(child);
            g_object_unref(f);
        }
        b->visit(path);
    });
    static GtkTargetEntry target = {const_cast<char *>("text/uri-list"), 0, 0};
    gtk_drag_source_set(b->tree, GDK_BUTTON1_MASK, &target, 1, GDK_ACTION_COPY);
    gtk_drag_dest_set(b->tree, GTK_DEST_DEFAULT_ALL, &target, 1, GDK_ACTION_COPY);
    g_signal_connect(
        tree, "drag-data-get",
        G_CALLBACK(+[](W, GdkDragContext *, GtkSelectionData *data, guint, guint, Browser *b) {
            auto paths = b->selected();
            vector<char *> list;
            for (auto &p : paths)
                list.push_back(p.data());
            list.push_back(nullptr);
            gtk_selection_data_set_uris(data, list.data());
        }),
        b);
    g_signal_connect(tree, "drag-data-received",
                     G_CALLBACK(+[](W, GdkDragContext *, int x, int y, GtkSelectionData *data, guint,
                                    guint, Browser *b) {
                         auto list = gtk_selection_data_get_uris(data);
                         if (!list)
                             return;
                         Paths files;
                         for (int i = 0; list[i]; i++)
                             files.push_back(list[i]);
                         g_strfreev(list);
                         string dest = b->uri;
                         GtkTreePath *p = nullptr;
                         if (gtk_tree_view_get_path_at_pos(GTK_TREE_VIEW(b->tree), x, y, &p, nullptr,
                                                           nullptr, nullptr)) {
                             GtkTreeIter i;
                             if (gtk_tree_model_get_iter(b->filtered, &i, p)) {
                                 gboolean folder;
                                 gtk_tree_model_get(b->filtered, &i, Folder, &folder, -1);
                                 if (folder)
                                     dest = b->value(i, Uri);
                             }
                             gtk_tree_path_free(p);
                         }
                         transfer(files, dest, false);
                     }),
                     b);
    append(b->page, "Files");
    b->visit(path);
    gtk_widget_grab_focus(b->tree);
}
int main(int argc, char **argv) {
    init("Files", "files", 1020, 610);
    prefs = g_settings_new("org.tidelight.files");
    notebook();
    auto action = [](W row, string title, string key, Action fn) {
        button(row, title, fn);
        if (!key.empty())
            bindKey(key, [=] {
                auto focus = gtk_window_get_focus(GTK_WINDOW(window));
                if (GTK_IS_EDITABLE(focus)) {
                    if (key == "<Ctrl>c")
                        return gtk_editable_copy_clipboard(GTK_EDITABLE(focus));
                    if (key == "<Ctrl>x")
                        return gtk_editable_cut_clipboard(GTK_EDITABLE(focus));
                    if (key == "<Ctrl>v")
                        return gtk_editable_paste_clipboard(GTK_EDITABLE(focus));
                    if (key == "Delete") {
                        g_signal_emit_by_name(focus, "delete-from-cursor", GTK_DELETE_CHARS, 1);
                        return;
                    }
                }
                fn();
            });
    };
    action(tools, "Back", "<Alt>Left", [] {
        auto b = active();
        if (!b->history.empty()) {
            auto path = b->history.back();
            b->history.pop_back();
            b->visit(path, false);
        }
    });
    action(tools, "Up", "<Alt>Up", [] {
        auto dir = g_file_new_for_uri(active()->uri.c_str());
        if (auto parent = g_file_get_parent(dir)) {
            active()->visit(take(g_file_get_uri(parent)));
            g_object_unref(parent);
        }
        g_object_unref(dir);
    });
    action(tools, "Refresh", "F5", [] { active()->visit(active()->uri, false); });
    action(tools, "+ Tab", "<Ctrl>t", [] { tab(active()->uri); });
    action(tools, "Close", "<Ctrl>w", closeTab);
    action(tools, "Network", "", [] {
        auto path = prompt("Network share URL", "smb://");
        if (!path.empty())
            active()->visit(path);
    });
    action(tools, "Hidden", "<Ctrl>h", [] {
        g_settings_set_boolean(prefs, "show-hidden", !g_settings_get_boolean(prefs, "show-hidden"));
        for (int i = 0; W p = gtk_notebook_get_nth_page(GTK_NOTEBOOK(tabs), i); i++) {
            auto b = static_cast<Browser *>(g_object_get_data(G_OBJECT(p), "browser"));
            gtk_tree_model_filter_refilter(GTK_TREE_MODEL_FILTER(b->filtered));
            b->count();
        }
    });
    action(tools, "Terminal", "<Ctrl><Shift>t", [] {
        auto path = take(g_filename_from_uri(active()->uri.c_str(), nullptr, nullptr));
        if (!path.empty())
            launch({"tidelight-terminal", "--directory", path});
    });
    action(tools, "Archive", "", [] {
        Paths args = {"file-roller", "--add"};
        for (auto &p : active()->selected())
            args.push_back(p);
        if (args.size() > 2)
            launch(args);
    });
    action(tools, "Extract", "", [] {
        auto files = active()->selected();
        if (!files.empty())
            launch({"file-roller", "--extract", files.front()});
    });
    W row = add(body, box());
    action(row, "New folder", "<Ctrl><Shift>n", [] {
        service("CreateFile",
                g_variant_new("(ssss)", active()->uri.c_str(), "inode/directory", display(), ""));
    });
    for (bool prop : {false, true})
        action(row, prop ? "Properties" : "Rename", prop ? "<Alt>Return" : "F2", [=] {
            auto files = active()->selected();
            if (!files.empty())
                service(prop ? "DisplayFileProperties" : "RenameFile",
                        g_variant_new("(sss)", files.front().c_str(), display(), ""));
        });
    action(row, "Copy", "<Ctrl>c", [] { active()->copy(false); });
    action(row, "Cut", "<Ctrl>x", [] { active()->copy(true); });
    action(row, "Paste", "<Ctrl>v", [] { active()->paste(); });
    action(row, "Trash", "Delete", [] {
        auto files = active()->selected();
        if (!files.empty() && ask("Move selected items to Trash?"))
            service("MoveToTrash", g_variant_new("(^asss)", pointers(files).data(), display(), ""),
                    "org.xfce.Trash");
    });
    action(row, "Restore", "<Ctrl>r", [] {
        auto origins = active()->selected(Origin), files = active()->selected();
        for (size_t i = 0; i < files.size(); i++)
            if (!origins[i].empty())
                transfer({files[i]}, take(g_path_get_dirname(origins[i].c_str())), true);
    });
    bindKey("<Ctrl>l", [] { gtk_widget_grab_focus(active()->loc); });
    bindKey("<Ctrl>f", [] { gtk_widget_grab_focus(active()->query); });
    tab(argc > 1 ? argv[1] : g_get_home_dir());
    return run();
}
