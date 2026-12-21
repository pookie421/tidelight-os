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
W backButton, forwardButton;
vector<std::pair<string, Action>> contextItems;
struct Browser {
    W page, tree, loc, query, fields, places;
    GtkListStore *store;
    GtkTreeModel *filtered;
    string uri, needle;
    Paths history, future;
    string title;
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
            say(gtk_tree_model_iter_n_children(filtered, nullptr) ? ""
                : needle.empty()                                  ? "Empty folder"
                                                                  : "No matching files");
    }
    void updateHeader() {
        gtk_header_bar_set_title(GTK_HEADER_BAR(header), title.c_str());
        gtk_widget_set_sensitive(backButton, !history.empty());
        gtk_widget_set_sensitive(forwardButton, !future.empty());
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
        if (remember && !uri.empty() && uri != next) {
            history.push_back(uri);
            future.clear();
        }
        if (next != uri)
            set(query, "");
        uri = next;
        set(loc, take(g_file_get_parse_name(dir)));
        auto name = take(g_file_get_basename(dir));
        if (name.empty())
            name = "/";
        title = text(loc) == g_get_home_dir() ? "Home" : name;
        gtk_places_sidebar_set_location(GTK_PLACES_SIDEBAR(places), dir);
        tabTitle(page, title);
        if (current() == page)
            updateHeader();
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
    b->fields = styled(row, "utility-strip");
    gtk_widget_set_no_show_all(row, true);
    b->loc = entry(row, "Path or network URL");
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(b->loc), GTK_ENTRY_ICON_PRIMARY, "folder-symbolic");
    b->query = entry(row, "Filter");
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(b->query), GTK_ENTRY_ICON_PRIMARY, "edit-find-symbolic");
    iconButton(row, "window-close-symbolic", "Hide location and filter", [b] {
        set(b->query, "");
        reveal(b->fields, false);
        gtk_widget_grab_focus(b->tree);
    });
    W layout = add(b->page, box(), true);
    gtk_box_set_spacing(GTK_BOX(layout), 0);
    W places = b->places = add(layout, gtk_places_sidebar_new());
    gtk_widget_set_hexpand(places, false);
    gtk_widget_set_size_request(places, 182, -1);
    styled(places, "places");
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
            g_object_set(icon, "xpad", 10, "stock-size", GTK_ICON_SIZE_LARGE_TOOLBAR, nullptr);
            gtk_tree_view_column_pack_start(c, icon, false);
            gtk_tree_view_column_add_attribute(c, icon, "gicon", Icon);
            gtk_tree_view_column_set_expand(c, true);
        }
        auto r = gtk_cell_renderer_text_new();
        g_object_set(r, "ypad", 7, "xpad", 9, nullptr);
        if (!i)
            g_object_set(r, "ellipsize", PANGO_ELLIPSIZE_MIDDLE, nullptr);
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
    add(layout, styled(scroll(b->tree), "canvas"), true);
    g_signal_connect(
        tree, "button-press-event",
        G_CALLBACK(+[](GtkTreeView *tree, GdkEventButton *e, gpointer) -> gboolean {
            if (e->button != 3)
                return false;
            GtkTreePath *path = nullptr;
            if (gtk_tree_view_get_path_at_pos(tree, e->x, e->y, &path, nullptr, nullptr, nullptr)) {
                auto selection = gtk_tree_view_get_selection(tree);
                if (!gtk_tree_selection_path_is_selected(selection, path)) {
                    gtk_tree_selection_unselect_all(selection);
                    gtk_tree_selection_select_path(selection, path);
                }
                gtk_tree_path_free(path);
            } else
                gtk_tree_selection_unselect_all(gtk_tree_view_get_selection(tree));
            auto menu = gtk_menu_new();
            bool selected =
                gtk_tree_selection_count_selected_rows(gtk_tree_view_get_selection(tree)) > 0;
            for (auto &pair : contextItems) {
                if (!selected && pair.first != "Paste" && pair.first != "New folder" &&
                    pair.first != "Open in Terminal")
                    continue;
                auto option = gtk_menu_item_new_with_label(pair.first.c_str());
                on(option, "activate", pair.second);
                gtk_menu_shell_append(GTK_MENU_SHELL(menu), option);
            }
            gtk_menu_attach_to_widget(GTK_MENU(menu), GTK_WIDGET(tree), nullptr);
            on(menu, "selection-done", [menu] { gtk_widget_destroy(menu); });
            gtk_widget_show_all(menu);
            gtk_menu_popup_at_pointer(GTK_MENU(menu), reinterpret_cast<GdkEvent *>(e));
            return true;
        }),
        nullptr);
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
        reveal(b->fields, false);
        gtk_widget_grab_focus(b->tree);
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
    W nav = cluster(tools);
    auto fields = [](bool filter) {
        auto b = active();
        reveal(b->fields, true);
        gtk_widget_set_visible(b->loc, !filter);
        gtk_widget_set_visible(b->query, filter);
        if (!filter) {
            set(b->query, "");
            auto dir = g_file_new_for_uri(b->uri.c_str());
            set(b->loc, take(g_file_get_parse_name(dir)));
            g_object_unref(dir);
        }
        auto w = filter ? b->query : b->loc;
        gtk_widget_grab_focus(w);
        gtk_editable_select_region(GTK_EDITABLE(w), 0, -1);
    };
    iconButton(trailing, "edit-find-symbolic", "Filter files", [=] { fields(true); });
    W fileMenu = overflow(trailing, "File actions");
    command("View", "Go to location…", [=] { fields(false); }, "<Ctrl>l");
    command("View", "Filter files", [=] { fields(true); }, "<Ctrl>f");
    item(fileMenu, "Go to location…", [=] { fields(false); });
    auto action = [=](string group, string title, string key, Action fn) {
        if (title == "Back")
            backButton = iconButton(nav, "go-previous-symbolic", title, fn);
        else if (title == "Forward")
            forwardButton = iconButton(nav, "go-next-symbolic", title, fn);
        else if (group == "View" || title == "New tab" || title == "New folder" ||
                 title == "Connect to server…" || title == "Open in Terminal")
            item(fileMenu, title, fn);
        if (group == "Edit" || title == "Properties" || title == "New folder" ||
            title == "Open in Terminal" || title == "Archive" || title == "Extract")
            contextItems.emplace_back(title, fn);
        Action invoke = [=] {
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
        };
        if (!key.empty())
            bindKey(key, invoke);
        command(group.c_str(), title, invoke, key);
    };
    for (bool back : {true, false})
        action("View", back ? "Back" : "Forward", back ? "<Alt>Left" : "<Alt>Right", [=] {
            auto b = active();
            auto &from = back ? b->history : b->future;
            if (from.empty())
                return;
            auto path = from.back();
            from.pop_back();
            (back ? b->future : b->history).push_back(b->uri);
            b->visit(path, false);
        });
    action("View", "Toggle sidebar", "F9", [] {
        auto sidebar = active()->places;
        gtk_widget_set_visible(sidebar, !gtk_widget_get_visible(sidebar));
    });
    action("File", "New folder", "<Ctrl><Shift>n", [] {
        service("CreateFile",
                g_variant_new("(ssss)", active()->uri.c_str(), "inode/directory", display(), ""));
    });
    action("File", "New window", "<Ctrl>n", [] { launch({"tidelight-files", active()->uri}); });
    action("View", "Parent folder", "<Alt>Up", [] {
        auto dir = g_file_new_for_uri(active()->uri.c_str());
        if (auto parent = g_file_get_parent(dir)) {
            active()->visit(take(g_file_get_uri(parent)));
            g_object_unref(parent);
        }
        g_object_unref(dir);
    });
    action("View", "Refresh", "F5", [] { active()->visit(active()->uri, false); });
    action("File", "New tab", "<Ctrl>t", [] { tab(active()->uri); });
    action("File", "Close tab", "<Ctrl>w", closeTab);
    divider(fileMenu);
    action("File", "Connect to server…", "", [] {
        auto path = prompt("Network share URL", "smb://");
        if (!path.empty())
            active()->visit(path);
    });
    action("View", "Toggle hidden files", "<Ctrl>h", [] {
        g_settings_set_boolean(prefs, "show-hidden", !g_settings_get_boolean(prefs, "show-hidden"));
        for (int i = 0; W p = gtk_notebook_get_nth_page(GTK_NOTEBOOK(tabs), i); i++) {
            auto b = static_cast<Browser *>(g_object_get_data(G_OBJECT(p), "browser"));
            gtk_tree_model_filter_refilter(GTK_TREE_MODEL_FILTER(b->filtered));
            b->count();
        }
    });
    action("File", "Open in Terminal", "<Ctrl><Shift>t", [] {
        auto path = take(g_filename_from_uri(active()->uri.c_str(), nullptr, nullptr));
        if (!path.empty())
            launch({"tidelight-terminal", "--directory", path});
    });
    action("File", "Archive", "", [] {
        Paths args = {"file-roller", "--add"};
        for (auto &p : active()->selected())
            args.push_back(p);
        if (args.size() > 2)
            launch(args);
    });
    action("File", "Extract", "", [] {
        auto files = active()->selected();
        if (!files.empty())
            launch({"file-roller", "--extract", files.front()});
    });
    for (bool prop : {false, true})
        action(prop ? "File" : "Edit", prop ? "Properties" : "Rename", prop ? "<Alt>Return" : "F2", [=] {
            auto files = active()->selected();
            if (!files.empty())
                service(prop ? "DisplayFileProperties" : "RenameFile",
                        g_variant_new("(sss)", files.front().c_str(), display(), ""));
        });
    action("Edit", "Copy", "<Ctrl>c", [] { active()->copy(false); });
    action("Edit", "Cut", "<Ctrl>x", [] { active()->copy(true); });
    action("Edit", "Paste", "<Ctrl>v", [] { active()->paste(); });
    action("Edit", "Trash", "Delete", [] {
        auto files = active()->selected();
        if (!files.empty() && ask("Move selected items to Trash?"))
            service("MoveToTrash", g_variant_new("(^asss)", pointers(files).data(), display(), ""),
                    "org.xfce.Trash");
    });
    action("Edit", "Restore", "<Ctrl>r", [] {
        auto origins = active()->selected(Origin), files = active()->selected();
        for (size_t i = 0; i < files.size(); i++)
            if (!origins[i].empty())
                transfer({files[i]}, take(g_path_get_dirname(origins[i].c_str())), true);
    });
    bindKey("<Ctrl>l", [=] { fields(false); });
    bindKey("<Ctrl>f", [=] { fields(true); });
    bindKey("Escape", [] {
        auto b = active();
        set(b->query, "");
        reveal(b->fields, false);
        gtk_widget_grab_focus(b->tree);
    });
    g_signal_connect_after(tabs, "switch-page", G_CALLBACK(+[](GtkNotebook *, W w, guint, gpointer) {
                               auto b =
                                   static_cast<Browser *>(g_object_get_data(G_OBJECT(w), "browser"));
                               b->updateHeader();
                               b->count();
                           }),
                           nullptr);
    tab(argc > 1 ? argv[1] : g_get_home_dir());
    return run();
}
