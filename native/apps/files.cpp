#include "file_tasks.hpp"
#include <sstream>
#include <unordered_map>
#include <unordered_set>

constexpr auto attributes = "standard::name,standard::display-name,standard::type,standard::is-hidden,"
                            "standard::size,standard::icon,time::modified";
using Paths = vector<string>;
GSettings *prefs;
using Op = fileops::Action;
void transfer(const Paths &files, const string &target, bool move) {
    if (!files.empty())
        fileui::execute(move ? Op::Move : Op::Copy, files, target);
}
string fold(const string &s) { return take(g_utf8_casefold(s.c_str(), -1)); }
enum Column { Name, Size, Modified, Uri, Folder, Hidden, Key, Bytes, Time, Icon, SortKey };
W backButton, forwardButton, nav, placesButton, createButton, filterButton;
W parentButton, pathDivider, pathButton;
constexpr int sortKeys[] = {Name, Bytes, Time};

string folderName(GFile *file) {
    if (g_file_peek_path(file) && g_str_equal(g_file_peek_path(file), g_get_home_dir()))
        return "Home";
    if (g_file_has_uri_scheme(file, "recent"))
        return "Recent";
    if (g_file_has_uri_scheme(file, "trash")) {
        auto root = g_file_new_for_uri("trash:///");
        bool trash = g_file_equal(root, file);
        g_object_unref(root);
        if (trash)
            return "Trash";
    }
    auto name = take(g_file_get_basename(file));
    return name.empty() ? "/" : take(g_filename_display_name(name.c_str()));
}

void newFolder(const string &uri) {
    auto name = prompt("New folder", "New Folder");
    if (!name.empty())
        fileui::execute(Op::NewFolder, {uri}, name);
}

string quantity(size_t n, const char *singular, const char *plural) {
    return std::to_string(n) + " " + (n == 1 ? singular : plural);
}
vector<std::pair<string, Action>> contextItems;
struct Browser {
    W page, tree, loc, query, fields, places, sidebar, canvas;
    W placesTitle, placeholder, illustration, heading, detail, recovery;
    bool compact = false, showPlaces = false, hideSidebar = false;
    bool loading = false, resumeField = false;
    guint resizeTask = 0;
    string parent, parentTitle, error;
    Paths reselect;
    GtkListStore *store;
    GtkTreeModel *filtered;
    string uri, needle;
    Paths history, future;
    string title;
    GCancellable *cancel = nullptr;
    GFileMonitor *monitor = nullptr;
    // GtkListStore iterators remain valid across sorting and changes to other rows.
    std::unordered_map<string, GtkTreeIter> rows;
    std::unordered_set<string> changed;
    guint timer = 0, batch = 0;
    GPtrArray *pending = nullptr;
    guint cursor = 0;
    bool busy = false;
    int column = Name;
    GtkSortType order = GTK_SORT_ASCENDING;
    ~Browser() {
        if (resizeTask)
            g_source_remove(resizeTask);
        stop();
        g_object_unref(filtered);
        g_object_unref(store);
    }
    void stop() {
        if (cancel)
            g_cancellable_cancel(cancel);
        g_clear_object(&cancel);
        if (monitor)
            g_signal_handlers_disconnect_by_data(monitor, this);
        g_clear_object(&monitor);
        if (batch) {
            g_source_remove(batch);
            gtk_tree_sortable_set_sort_column_id(GTK_TREE_SORTABLE(store), column, order);
        }
        batch = cursor = 0;
        g_clear_pointer(&pending, g_ptr_array_unref);
        rows.clear();
        changed.clear();
        busy = false;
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
        auto rows = gtk_tree_selection_get_selected_rows(selection(), nullptr);
        for (auto p = rows; p; p = p->next) {
            GtkTreeIter iter;
            if (gtk_tree_model_get_iter(filtered, &iter, static_cast<GtkTreePath *>(p->data)))
                result.push_back(value(iter, col));
        }
        g_list_free_full(rows, reinterpret_cast<GDestroyNotify>(gtk_tree_path_free));
        return result;
    }
    GtkTreeSelection *selection() const { return gtk_tree_view_get_selection(GTK_TREE_VIEW(tree)); }
    bool inTrash() const { return uri.rfind("trash:", 0) == 0; }
    bool canCreate() const { return !inTrash() && uri.rfind("recent:", 0) != 0 && error.empty(); }

    void emptyView(const char *icon, int pixels, const char *title, const char *message,
                   const char *action = nullptr) {
        gtk_image_set_from_icon_name(GTK_IMAGE(illustration), icon, GTK_ICON_SIZE_DIALOG);
        gtk_image_set_pixel_size(GTK_IMAGE(illustration), pixels);
        auto style = gtk_widget_get_style_context(illustration);
        if (error.empty())
            gtk_style_context_remove_class(style, "warning");
        else
            gtk_style_context_add_class(style, "warning");
        gtk_label_set_text(GTK_LABEL(heading), title);
        gtk_label_set_text(GTK_LABEL(detail), message);
        gtk_widget_set_visible(recovery, action != nullptr);
        if (action) {
            gtk_button_set_label(GTK_BUTTON(recovery), action);
            if (gtk_widget_has_focus(tree))
                gtk_widget_grab_focus(recovery);
        }
    }
    void count() {
        if (page != current())
            return;
        int n = gtk_tree_model_iter_n_children(filtered, nullptr);
        int chosen = gtk_tree_selection_count_selected_rows(selection());
        if (showPlaces) {
            say("Choose a location");
            return;
        }
        gtk_widget_set_sensitive(createButton, canCreate() && !loading);
        gtk_widget_set_visible(placeholder, !n && !loading);
        if (loading) {
            say("Loading " + title + "…");
            return;
        }
        if (!n) {
            if (!error.empty())
                emptyView("tidelight-warning-symbolic", 48, "Could not open folder", error.c_str(),
                          "Try again");
            else if (!needle.empty())
                emptyView("edit-find-symbolic", 48, "No matching files",
                          "Try a shorter name or clear the filter.", "Clear filter");
            else if (inTrash())
                emptyView("tidelight-trash", 72, "Trash is empty",
                          "Items moved to Trash will appear here.");
            else if (canCreate())
                emptyView("tidelight-files", 72, "This folder is empty",
                          "Drag files here to copy them.", "New folder…");
            else
                emptyView("tidelight-files", 72, "No recent files",
                          "Files you open will appear here.");
        }
        string summary = quantity(n, "item", "items");
        if (!error.empty())
            summary = "Folder unavailable";
        else if (!needle.empty())
            summary = quantity(n, "match", "matches");
        if (chosen)
            summary = std::to_string(chosen) + " of " + summary + " selected";
        auto view = GTK_TREE_VIEW(tree);
        if (column == Bytes && !gtk_tree_view_column_get_visible(gtk_tree_view_get_column(view, 1)))
            summary += order == GTK_SORT_ASCENDING ? "   ·   Smallest first" : "   ·   Largest first";
        if (column == Time && !gtk_tree_view_column_get_visible(gtk_tree_view_get_column(view, 2)))
            summary += order == GTK_SORT_ASCENDING ? "   ·   Oldest first" : "   ·   Newest first";
        if (g_settings_get_boolean(prefs, "show-hidden"))
            summary += "   ·   Hidden files shown";
        say(summary, !error.empty());
    }
    void loadFailed(GError *e) {
        busy = loading = false;
        if (g_error_matches(e, G_IO_ERROR, G_IO_ERROR_NOT_FOUND))
            error = "The folder may have been moved or renamed.";
        else if (g_error_matches(e, G_IO_ERROR, G_IO_ERROR_PERMISSION_DENIED))
            error = "You don’t have permission to view this folder.";
        else
            error = e->message;
        count();
    }
    void updateHeader() {
        gtk_header_bar_set_title(GTK_HEADER_BAR(header), title.c_str());
        gtk_widget_set_sensitive(backButton, !history.empty());
        gtk_widget_set_sensitive(forwardButton, !future.empty());
        gtk_widget_set_visible(nav, !compact);
        gtk_widget_set_visible(placesButton, compact);
        gtk_button_set_label(GTK_BUTTON(placesButton), showPlaces ? "Files" : "Places");
        describe(placesButton, showPlaces ? "Files (F9)" : "Places (F9)");
        gtk_widget_set_visible(createButton, !compact);
        gtk_widget_set_visible(parentButton, !compact && !parent.empty());
        gtk_widget_set_visible(pathDivider, !compact && !parent.empty());
        gtk_label_set_text(GTK_LABEL(gtk_bin_get_child(GTK_BIN(parentButton))), parentTitle.c_str());
        gtk_label_set_text(GTK_LABEL(gtk_bin_get_child(GTK_BIN(pathButton))),
                           showPlaces ? "Places" : title.c_str());
        describe(parentButton, "Go to " + parentTitle);
        describe(pathButton, showPlaces ? "Return to files" : title + " · Edit location (Ctrl+L)");
        auto style = gtk_widget_get_style_context(filterButton);
        if (!showPlaces && gtk_widget_get_visible(fields) && gtk_widget_get_visible(query))
            gtk_style_context_add_class(style, "filter-open");
        else
            gtk_style_context_remove_class(style, "filter-open");
    }
    void layout() {
        gtk_widget_set_visible(placesTitle, !compact);
        gtk_widget_set_visible(sidebar, compact ? showPlaces : !hideSidebar);
        gtk_widget_set_visible(canvas, !showPlaces);
        gtk_box_set_child_packing(GTK_BOX(gtk_widget_get_parent(sidebar)), sidebar,
                                  compact, true, 0, GTK_PACK_START);
        if (page == current()) {
            updateHeader();
            count();
        }
    }
    void togglePlaces() {
        if (!compact) {
            hideSidebar = !hideSidebar;
            layout();
            return;
        }
        if (!showPlaces)
            resumeField = gtk_widget_has_focus(query) || gtk_widget_has_focus(loc);
        showPlaces = !showPlaces;
        layout();
        if (showPlaces)
            gtk_widget_child_focus(places, GTK_DIR_TAB_FORWARD);
        else if (resumeField && gtk_widget_get_visible(fields))
            gtk_widget_grab_focus(gtk_widget_get_visible(query) ? query : loc);
        else {
            // GtkTreeView can select the first row on focus. Returning from
            // Places must not silently add an item to a future file operation.
            bool empty = !gtk_tree_selection_count_selected_rows(selection());
            gtk_widget_grab_focus(tree);
            if (empty)
                gtk_tree_selection_unselect_all(selection());
        }
    }
    void resize(int width) {
        auto view = GTK_TREE_VIEW(tree);
        auto modified = gtk_tree_view_get_column(view, 2);
        auto size = gtk_tree_view_get_column(view, 1);
        if (compact == (width < 760) && gtk_tree_view_column_get_visible(modified) == (width >= 500) &&
            gtk_tree_view_column_get_visible(size) == (width >= 380))
            return;
        gtk_tree_view_column_set_visible(modified, width >= 500);
        gtk_tree_view_column_set_visible(size, width >= 380);
        if (compact != (width < 760)) {
            compact = width < 760;
            showPlaces = false;
            layout();
        } else
            count();
    }
    // GTK 3 can discard a child's resize request during its parent's allocation.
    // Apply only the latest width once allocation has finished.
    void queueResize() {
        if (resizeTask)
            return;
        resizeTask = g_idle_add(+[](gpointer data) -> gboolean {
            auto b = static_cast<Browser *>(data);
            b->resizeTask = 0;
            int width = gtk_widget_get_allocated_width(b->page);
            if (width > 1)
                b->resize(width);
            return false;
        }, this);
    }
    void closeFields() {
        set(query, "");
        reveal(fields, false);
        updateHeader();
        gtk_widget_grab_focus(tree);
    }
    void sort(int key) {
        order = key == column && order == GTK_SORT_ASCENDING ? GTK_SORT_DESCENDING : GTK_SORT_ASCENDING;
        column = key;
        if (!batch)
            gtk_tree_sortable_set_sort_column_id(GTK_TREE_SORTABLE(store), column, order);
        for (int i = 0; i < 3; ++i) {
            auto c = gtk_tree_view_get_column(GTK_TREE_VIEW(tree), i);
            gtk_tree_view_column_set_sort_indicator(c, sortKeys[i] == column);
            gtk_tree_view_column_set_sort_order(c, order);
        }
        count();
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
        auto key = fold(name);
        auto sortKey = take(g_utf8_collate_key(key.c_str(), -1));
        auto [row, added] = rows.try_emplace(path);
        if (added)
            gtk_list_store_append(store, &row->second);
        gtk_list_store_set(store, &row->second, Name, name, Size, folder ? "" : take(g_format_size(size)).c_str(),
            Modified, stamp.c_str(), Uri, path.c_str(), Folder, folder, Hidden,
            g_file_info_get_is_hidden(info), Key, key.c_str(), Bytes, size, Time,
            g_file_info_get_attribute_uint64(info, "time::modified"), Icon, g_file_info_get_icon(info),
            SortKey, sortKey.c_str(), -1);
    }

    void scheduleChanges() {
        if (timer || busy || changed.empty())
            return;
        timer = g_timeout_add(100, +[](gpointer data) -> gboolean {
            auto b = static_cast<Browser *>(data);
            b->timer = 0;
            b->refreshChanges();
            return false;
        }, this);
    }

    void refreshChanges() {
        struct Update {
            string path;
            GFileInfo *info = nullptr;
            bool missing = false;
            ~Update() { g_clear_object(&info); }
        };
        // Serialize small groups so a second change cannot be overwritten by a stale response.
        busy = true;
        auto updates = new vector<Update>(std::min<size_t>(changed.size(), 128));
        for (auto &u : *updates) {
            u.path = *changed.begin();
            changed.erase(changed.begin());
        }
        auto dir = g_file_new_for_uri(uri.c_str());
        auto task = g_task_new(dir, cancel, +[](GObject *dir, GAsyncResult *result, gpointer data) {
            auto t = G_TASK(result);
            if (g_cancellable_is_cancelled(g_task_get_cancellable(t)))
                return;
            auto b = static_cast<Browser *>(data);
            for (auto &u : *static_cast<vector<Update> *>(g_task_get_task_data(t))) {
                if (u.info)
                    b->insert(G_FILE(dir), u.info);
                else if (u.missing) {
                    auto row = b->rows.find(u.path);
                    if (row != b->rows.end()) {
                        gtk_list_store_remove(b->store, &row->second);
                        b->rows.erase(row);
                    }
                }
            }
            b->busy = false;
            b->count();
            b->scheduleChanges();
        }, this);
        g_task_set_task_data(task, updates, +[](gpointer p) { delete static_cast<vector<Update> *>(p); });
        g_task_run_in_thread(task, +[](GTask *t, gpointer, gpointer data, GCancellable *cancel) {
            for (auto &u : *static_cast<vector<Update> *>(data)) {
                if (g_cancellable_is_cancelled(cancel))
                    break;
                auto file = g_file_new_for_uri(u.path.c_str());
                GError *error = nullptr;
                u.info = g_file_query_info(file, attributes, G_FILE_QUERY_INFO_NONE, cancel, &error);
                u.missing = g_error_matches(error, G_IO_ERROR, G_IO_ERROR_NOT_FOUND);
                g_clear_error(&error);
                g_object_unref(file);
            }
            g_task_return_boolean(t, true);
        });
        g_object_unref(task);
        g_object_unref(dir);
    }

    gboolean populate() {
        auto dir = g_file_new_for_uri(uri.c_str());
        auto deadline = g_get_monotonic_time() + 5000;
        do {
            if (cursor == pending->len)
                break;
            insert(dir, G_FILE_INFO(pending->pdata[cursor++]));
        } while (g_get_monotonic_time() < deadline);
        g_object_unref(dir);
        if (cursor < pending->len)
            return true;
        g_clear_pointer(&pending, g_ptr_array_unref);
        batch = 0;
        gtk_tree_sortable_set_sort_column_id(GTK_TREE_SORTABLE(store), column, order);
        for (auto &path : reselect) {
            GtkTreeIter visible;
            auto found = rows.find(path);
            if (found != rows.end() && gtk_tree_model_filter_convert_child_iter_to_iter(
                    GTK_TREE_MODEL_FILTER(filtered), &visible, &found->second))
                gtk_tree_selection_select_iter(selection(), &visible);
        }
        reselect.clear();
        busy = loading = false;
        count();
        scheduleChanges();
        return false;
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
        loading = busy = true;
        error.clear();
        if (next != uri)
            reselect.clear();
        else if (reselect.empty())
            reselect = selected();
        if (showPlaces) {
            showPlaces = false;
            layout();
        }
        if (next != uri) {
            set(query, "");
            reveal(fields, false);
        }
        uri = next;
        set(loc, take(g_file_get_parse_name(dir)));
        title = folderName(dir);
        parent.clear();
        parentTitle.clear();
        if (auto up = g_file_get_parent(dir)) {
            parent = take(g_file_get_uri(up));
            parentTitle = folderName(up);
            g_object_unref(up);
        }
        gtk_places_sidebar_set_location(GTK_PLACES_SIDEBAR(places), dir);
        tabTitle(page, title);
        if (current() == page)
            updateHeader();
        gtk_list_store_clear(store);
        count();
        // Start watching before enumeration so changes during a long load are replayed.
        monitor = g_file_monitor_directory(dir, G_FILE_MONITOR_NONE, cancel, nullptr);
        if (monitor)
            g_signal_connect(monitor, "changed", G_CALLBACK(+[](GFileMonitor *, GFile *file,
                    GFile *other, GFileMonitorEvent, Browser *b) {
                auto parent = g_file_new_for_uri(b->uri.c_str());
                for (auto f : {file, other})
                    if (f && g_file_has_parent(f, parent))
                        b->changed.insert(take(g_file_get_uri(f)));
                g_object_unref(parent);
                b->scheduleChanges();
            }), this);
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
                            if (!g_cancellable_is_cancelled(g_task_get_cancellable(t))) {
                                if (!e || g_error_matches(e, G_IO_ERROR, G_IO_ERROR_ALREADY_MOUNTED))
                                    b->visit(b->uri, false, false);
                                else
                                    b->loadFailed(e);
                            }
                            g_clear_error(&e);
                            g_object_unref(t);
                        },
                        g_object_ref(t));
                    g_object_unref(op);
                    return;
                }
                if (e) {
                    b->loadFailed(e);
                    g_error_free(e);
                    return;
                }
                auto sortable = GTK_TREE_SORTABLE(b->store);
                gtk_tree_sortable_get_sort_column_id(sortable, &b->column, &b->order);
                gtk_tree_sortable_set_sort_column_id(sortable, GTK_TREE_SORTABLE_UNSORTED_SORT_COLUMN_ID,
                                                     GTK_SORT_ASCENDING);
                b->pending = list;
                b->batch = g_idle_add(+[](gpointer p) { return static_cast<Browser *>(p)->populate(); }, b);
            },
            this);
        g_task_set_task_data(task, GINT_TO_POINTER(mount), nullptr);
        g_task_run_in_thread(
            task, +[](GTask *task, gpointer source, gpointer, GCancellable *cancel) {
                GError *e = nullptr;
                auto stream = g_file_enumerate_children(G_FILE(source),
                                                        attributes,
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
        say(quantity(paths.size(), "item", "items") + (cut ? " ready to move" : " copied to clipboard"));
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
        if (!paths.empty() &&
            (!cut || ask("Move " + quantity(paths.size(), "item", "items") + " here?", "Move")))
            transfer(paths, uri, cut);
    }
};
Browser *active() { return static_cast<Browser *>(g_object_get_data(G_OBJECT(current()), "browser")); }
void showContext(GtkTreeView *tree, GdkEvent *event) {
    auto b = active();
    int n = gtk_tree_selection_count_selected_rows(b->selection());
    auto menu = gtk_menu_new();
    for (auto &[label, fn] : contextItems) {
        if (!n && label != "Paste" && label != "New folder" && label != "Open in Terminal")
            continue;
        if (n != 1 && (label == "Rename" || label == "Properties" || label == "Extract"))
            continue;
        if (label == "Rename" && !b->canCreate())
            continue;
        if ((label == "Restore" && !b->inTrash()) || (label == "Move to Trash" && b->inTrash()))
            continue;
        if ((label == "New folder" || label == "Paste") && !b->canCreate())
            continue;
        auto option = gtk_menu_item_new_with_label(label.c_str());
        on(option, "activate", fn);
        gtk_menu_shell_append(GTK_MENU_SHELL(menu), option);
    }
    gtk_menu_attach_to_widget(GTK_MENU(menu), GTK_WIDGET(tree), nullptr);
    on(menu, "selection-done", [menu] { gtk_widget_destroy(menu); });
    gtk_widget_show_all(menu);
    if (event) {
        gtk_menu_popup_at_pointer(GTK_MENU(menu), event);
        return;
    }
    GtkTreePath *cursor = nullptr;
    gtk_tree_view_get_cursor(tree, &cursor, nullptr);
    GdkRectangle cell{12, 6, 1, 1};
    if (cursor) {
        gtk_tree_view_get_cell_area(tree, cursor, gtk_tree_view_get_column(tree, 0), &cell);
        gtk_tree_path_free(cursor);
    }
    gtk_menu_popup_at_rect(GTK_MENU(menu), gtk_tree_view_get_bin_window(tree), &cell,
                           GDK_GRAVITY_SOUTH_WEST, GDK_GRAVITY_NORTH_WEST, nullptr);
    gtk_menu_shell_select_first(GTK_MENU_SHELL(menu), true);
}

void tab(string path) {
    auto b = new Browser{};
    b->page = box(true);
    gtk_box_set_spacing(GTK_BOX(b->page), 0);
    g_object_set_data_full(
        G_OBJECT(b->page), "browser", b, +[](gpointer p) { delete static_cast<Browser *>(p); });
    W layout = add(b->page, box(), true);
    gtk_box_set_spacing(GTK_BOX(layout), 0);
    b->sidebar = add(layout, styled(box(true), "files-sidebar"));
    gtk_box_set_spacing(GTK_BOX(b->sidebar), 0);
    b->placesTitle = add(b->sidebar, styled(gtk_label_new("Places"), "places-title"));
    gtk_label_set_xalign(GTK_LABEL(b->placesTitle), 0);
    W places = b->places = add(b->sidebar, gtk_places_sidebar_new(), true);
    gtk_widget_set_hexpand(places, false);
    gtk_widget_set_size_request(places, 196, -1);
    styled(places, "places");
    gtk_places_sidebar_set_show_trash(GTK_PLACES_SIDEBAR(places), true);
    gtk_places_sidebar_set_show_recent(GTK_PLACES_SIDEBAR(places), false);
    g_signal_connect(places, "open-location",
                     G_CALLBACK(+[](GtkPlacesSidebar *, GFile *f, GtkPlacesOpenFlags, Browser *b) {
                         b->visit(take(g_file_get_uri(f)));
                         gtk_widget_grab_focus(b->tree);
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
            gtk_tree_model_get(m, a, Folder, &x, SortKey, &s, -1);
            gtk_tree_model_get(m, b, Folder, &y, SortKey, &t, -1);
            int result = x == y ? g_strcmp0(s, t) : y - x;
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
            bool ok = key && (!hidden || g_settings_get_boolean(prefs, "show-hidden")) &&
                      strstr(key, b->needle.c_str());
            g_free(key);
            return ok;
        },
        b, nullptr);
    b->tree = gtk_tree_view_new_with_model(b->filtered);
    auto tree = GTK_TREE_VIEW(b->tree);
    g_settings_bind(prefs, "single-click", tree, "activate-on-single-click", G_SETTINGS_BIND_GET);
    atk_object_set_name(gtk_widget_get_accessible(b->tree), "Folder contents");
    gtk_tree_selection_set_mode(b->selection(), GTK_SELECTION_MULTIPLE);
    // Filenames may contain markup characters. Use plain text for the full name.
    gtk_widget_set_has_tooltip(b->tree, true);
    g_signal_connect(tree, "query-tooltip", G_CALLBACK(+[](GtkTreeView *tree, gint x, gint y,
            gboolean keyboard, GtkTooltip *tooltip, Browser *b) -> gboolean {
        GtkTreeIter iter;
        GtkTreePath *path;
        if (!gtk_tree_view_get_tooltip_context(tree, &x, &y, keyboard, nullptr, &path, &iter))
            return false;
        gtk_tooltip_set_text(tooltip, b->value(iter, Name).c_str());
        gtk_tree_view_set_tooltip_row(tree, tooltip, path);
        gtk_tree_path_free(path);
        return true;
    }), b);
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
        g_object_set(r, "ypad", 9, "xpad", i ? 14 : 4, nullptr);
        if (i) {
            gtk_tree_view_column_set_alignment(c, 1.0f);
            g_object_set(r, "xalign", 1.0f, nullptr);
        }
        if (!i)
            g_object_set(r, "ellipsize", PANGO_ELLIPSIZE_MIDDLE, nullptr);
        gtk_tree_view_column_pack_start(c, r, true);
        gtk_tree_view_column_add_attribute(c, r, "text", i);
        gtk_tree_view_append_column(tree, c);
        gtk_tree_view_column_set_clickable(c, true);
        gtk_tree_view_column_set_sort_indicator(c, i == 0);
        gtk_tree_view_column_set_sort_order(c, GTK_SORT_ASCENDING);
        g_signal_connect(c, "clicked", G_CALLBACK(+[](GtkTreeViewColumn *, gpointer key) {
            active()->sort(GPOINTER_TO_INT(key));
        }), GINT_TO_POINTER(sortKeys[i]));
    }
    b->canvas = add(layout, box(true), true);
    gtk_box_set_spacing(GTK_BOX(b->canvas), 0);
    W row = add(b->canvas, box());
    b->fields = styled(row, "utility-strip");
    gtk_widget_set_no_show_all(row, true);
    b->loc = entry(row, "Path or network URL");
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(b->loc), GTK_ENTRY_ICON_PRIMARY, "folder-symbolic");
    b->query = entry(row, "Filter this folder");
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(b->query), GTK_ENTRY_ICON_PRIMARY, "edit-find-symbolic");
    iconButton(row, "window-close-symbolic", "Hide location and filter", [b] { b->closeFields(); });
    W overlay = add(b->canvas, gtk_overlay_new(), true);
    gtk_container_add(GTK_CONTAINER(overlay), styled(scroll(b->tree), "canvas"));
    b->placeholder = styled(box(true), "files-placeholder");
    gtk_overlay_add_overlay(GTK_OVERLAY(overlay), b->placeholder);
    gtk_widget_set_halign(b->placeholder, GTK_ALIGN_CENTER);
    gtk_widget_set_valign(b->placeholder, GTK_ALIGN_CENTER);
    gtk_widget_set_margin_top(b->placeholder, 36);
    gtk_widget_set_margin_start(b->placeholder, 12);
    gtk_widget_set_margin_end(b->placeholder, 12);
    b->illustration = add(b->placeholder, gtk_image_new());
    b->heading = add(b->placeholder, styled(gtk_label_new(""), "app-title"));
    b->detail = add(b->placeholder, styled(gtk_label_new(""), "muted"));
    gtk_label_set_justify(GTK_LABEL(b->detail), GTK_JUSTIFY_CENTER);
    gtk_label_set_line_wrap(GTK_LABEL(b->detail), true);
    gtk_label_set_line_wrap_mode(GTK_LABEL(b->detail), PANGO_WRAP_WORD_CHAR);
    gtk_label_set_max_width_chars(GTK_LABEL(b->detail), 36);
    gtk_label_set_line_wrap(GTK_LABEL(b->heading), true);
    gtk_label_set_justify(GTK_LABEL(b->heading), GTK_JUSTIFY_CENTER);
    gtk_label_set_ellipsize(GTK_LABEL(b->detail), PANGO_ELLIPSIZE_END);
    gtk_label_set_lines(GTK_LABEL(b->detail), 3);
    b->recovery = styled(button(b->placeholder, "", [b] {
        if (!b->error.empty())
            b->visit(b->uri, false);
        else if (!b->needle.empty())
            b->closeFields();
        else if (b->canCreate())
            newFolder(b->uri);
    }), "suggested-action");
    gtk_widget_set_halign(b->recovery, GTK_ALIGN_CENTER);
    for (auto w : {b->placeholder, b->sidebar, b->canvas}) {
        gtk_widget_show_all(w);
        gtk_widget_set_no_show_all(w, true);
    }
    gtk_widget_hide(b->placeholder);
    g_signal_connect(b->page, "size-allocate", G_CALLBACK(+[](W, GtkAllocation *a, Browser *b) {
        if (a->width > 1)
            b->queueResize();
    }), b);
    g_signal_connect(b->selection(), "changed", G_CALLBACK(+[](GtkTreeSelection *, Browser *b) {
        if (!b->loading)
            b->count();
    }), b);
    on(b->page, "destroy", [b] {
        g_signal_handlers_disconnect_by_data(b->selection(), b);
        if (b->resizeTask) {
            g_source_remove(b->resizeTask);
            b->resizeTask = 0;
        }
    });
    g_signal_connect(tree, "popup-menu", G_CALLBACK(+[](GtkTreeView *tree, gpointer) -> gboolean {
        showContext(tree, nullptr);
        return true;
    }), nullptr);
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
            showContext(tree, reinterpret_cast<GdkEvent *>(e));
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
        reveal(b->fields, false);
        b->visit(path);
        gtk_widget_grab_focus(b->tree);
    });
    static GtkTargetEntry target = {const_cast<char *>("text/uri-list"), 0, 0};
    g_signal_connect(tree, "drag-begin", G_CALLBACK(+[](W, GdkDragContext *, gpointer) {
        say("Drag to copy to another folder");
    }), nullptr);
    g_signal_connect(tree, "drag-end", G_CALLBACK(+[](W, GdkDragContext *, Browser *b) {
        b->count();
    }), b);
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
    // Prism desktop uses the same GTK conflict dialogs and worker as Files.
    if (argc >= 5 && string(argv[1]) == "--desktop-operation") {
        string mode = argv[2];
        if (mode != "move" && mode != "copy" && mode != "trash")
            return 2;
        Paths files(argv + 4, argv + argc);
        bool complete = fileui::execute(mode == "move" ? Op::Move : mode == "copy" ? Op::Copy : Op::Trash,
                                        files, argv[3]);
        return complete ? 0 : 1;
    }
    prefs = g_settings_new("org.tidelight.files");
    notebook();
    styled(window, "files");
    nav = historyGroup(tools);
    placesButton = styled(button(tools, "Places", [] { active()->togglePlaces(); }), "flat");
    styled(placesButton, "places-link");
    gtk_button_set_image(GTK_BUTTON(placesButton), glyph("go-previous-symbolic"));
    gtk_button_set_always_show_image(GTK_BUTTON(placesButton), true);
    auto fields = [](bool filter) {
        auto b = active();
        if (b->showPlaces)
            b->togglePlaces();
        reveal(b->fields, true);
        gtk_widget_set_visible(b->loc, !filter);
        gtk_widget_set_visible(b->query, filter);
        if (!filter) {
            set(b->query, "");
            auto dir = g_file_new_for_uri(b->uri.c_str());
            set(b->loc, take(g_file_get_parse_name(dir)));
            g_object_unref(dir);
        }
        b->updateHeader();
        auto w = filter ? b->query : b->loc;
        gtk_widget_grab_focus(w);
        gtk_editable_select_region(GTK_EDITABLE(w), 0, -1);
    };
    W trail = styled(box(), "file-path");
    gtk_box_set_spacing(GTK_BOX(trail), 0);
    gtk_header_bar_set_custom_title(GTK_HEADER_BAR(header), trail);
    auto goUp = [] {
        auto b = active();
        if (!b->parent.empty())
            b->visit(b->parent);
    };
    parentButton = styled(button(trail, "Parent", goUp), "flat");
    styled(parentButton, "parent-folder");
    pathDivider = add(trail, glyph("go-next-symbolic"));
    pathButton = styled(button(trail, "Folder", [=] {
        if (active()->showPlaces)
            active()->togglePlaces();
        else
            fields(false);
    }), "flat");
    for (auto w : {parentButton, pathButton}) {
        auto label = GTK_LABEL(gtk_bin_get_child(GTK_BIN(w)));
        gtk_label_set_ellipsize(label, PANGO_ELLIPSIZE_MIDDLE);
        gtk_label_set_max_width_chars(label, w == parentButton ? 14 : 22);
    }
    auto create = [] {
        auto b = active();
        if (b->canCreate() && !b->loading && !b->showPlaces)
            newFolder(b->uri);
    };
    createButton = iconButton(trailing, "folder-new-symbolic", "New folder", create);
    filterButton = iconButton(trailing, "edit-find-symbolic", "Filter files", [=] {
        auto b = active();
        if (!b->showPlaces && gtk_widget_get_visible(b->fields) && gtk_widget_get_visible(b->query))
            b->closeFields();
        else
            fields(true);
    });
    W fileMenu = overflow(trailing, "File actions");
    command("View", "Go to location…", [=] { fields(false); }, "<Ctrl>l");
    command("View", "Filter files", [=] { fields(true); }, "<Ctrl>f");
    item(fileMenu, "Go to location…", [=] { fields(false); });
    auto action = [=](string group, string title, string key, Action fn) {
        if (title == "Back" || title == "Forward") {
            W entry = item(fileMenu, title, fn);
            gtk_widget_set_no_show_all(entry, true);
            on(fileMenu, "map", [entry, title] {
                auto b = active();
                gtk_widget_set_visible(entry, b->compact);
                gtk_widget_set_sensitive(entry, !(title == "Back" ? b->history : b->future).empty());
            });
        }
        if (title == "Back")
            backButton = iconButton(nav, "go-previous-symbolic", title, fn);
        else if (title == "Forward")
            forwardButton = iconButton(nav, "go-next-symbolic", title, fn);
        else if (group == "View" || title == "New tab" || title == "New folder" ||
                 title == "Connect to server…" || title == "Open in Terminal") {
            auto entry = item(fileMenu, title, fn);
            if (title == "New folder")
                on(fileMenu, "map", [entry] {
                    auto b = active();
                    gtk_widget_set_sensitive(entry, !b->showPlaces && b->canCreate() && !b->loading);
                });
        }
        if (group == "Edit" || title == "Properties" || title == "New folder" ||
            title == "Open in Terminal" || title == "Archive" || title == "Extract")
            contextItems.emplace_back(title, fn);
        Action invoke = [=] {
            if (active()->showPlaces && (group == "Edit" || title == "Properties" ||
                                        title == "Archive" || title == "Extract"))
                return;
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
    action("View", "Toggle Places", "F9", [] { active()->togglePlaces(); });
    action("File", "New folder", "<Ctrl><Shift>n", create);
    action("File", "New window", "<Ctrl>n", [] { launch({"tidelight-files", active()->uri}); });
    action("View", "Parent folder", "<Alt>Up", goUp);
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
            if (files.size() != 1)
                return;
            if (prop)
                fileui::execute(Op::Properties, files);
            else if (active()->canCreate()) {
                auto names = active()->selected(Name);
                auto name = prompt("Rename", names.front());
                if (!name.empty() && name != names.front())
                    fileui::execute(Op::Rename, files, name);
            }
        });
    action("Edit", "Copy", "<Ctrl>c", [] { active()->copy(false); });
    action("Edit", "Cut", "<Ctrl>x", [] { active()->copy(true); });
    action("Edit", "Paste", "<Ctrl>v", [] {
        if (active()->canCreate())
            active()->paste();
    });
    action("Edit", "Move to Trash", "Delete", [] {
        if (active()->inTrash())
            return;
        auto files = active()->selected();
        if (!files.empty() && ask("Move " + quantity(files.size(), "item", "items") +
                                  " to Trash?", "Move to Trash", true))
            fileui::execute(Op::Trash, files);
    });
    action("Edit", "Restore", "<Ctrl>r", [] {
        if (active()->inTrash())
            fileui::execute(Op::Restore, active()->selected());
    });
    bindKey("<Ctrl>l", [=] { fields(false); });
    bindKey("<Ctrl>f", [=] { fields(true); });
    bindKey("Escape", [] {
        auto b = active();
        if (b->showPlaces)
            b->togglePlaces();
        else
            b->closeFields();
    });
    for (auto w : {nav, placesButton, createButton, parentButton, pathDivider}) {
        gtk_widget_show_all(w);
        gtk_widget_set_no_show_all(w, true);
    }
    g_signal_connect_after(tabs, "switch-page", G_CALLBACK(+[](GtkNotebook *, W w, guint, gpointer) {
                               auto b =
                                   static_cast<Browser *>(g_object_get_data(G_OBJECT(w), "browser"));
                               int width = gtk_widget_get_allocated_width(tabs);
                               if (width > 1)
                                   b->resize(width);
                               b->layout();
                           }),
                           nullptr);
    tab(argc > 1 ? argv[1] : g_get_home_dir());
    return run();
}
