#pragma once
#include <gtk/gtk.h>
#include <unistd.h>
#include <algorithm>
#include <cmath>
#include <functional>
#include <memory>
#include <string>
#include <vector>

using std::string;
using std::vector;
using W = GtkWidget *;
using Action = std::function<void()>;
inline W window, body, tools, trailing, header, status, tabs;
inline Action closePage;
inline string take(char *s) {
    string value = s ? s : "";
    g_free(s);
    return value;
}
inline W styled(W w, const char *cls) {
    gtk_style_context_add_class(gtk_widget_get_style_context(w), cls);
    return w;
}
inline void say(const string &msg, bool error = false) {
    auto style = gtk_widget_get_style_context(status);
    if (error)
        gtk_style_context_add_class(style, "notice-error");
    else
        gtk_style_context_remove_class(style, "notice-error");
    gtk_label_set_text(GTK_LABEL(status), msg.c_str());
    gtk_widget_set_tooltip_text(status, msg.empty() ? nullptr : msg.c_str());
    gtk_widget_set_visible(status, !msg.empty());
}
inline bool failed(GError *e) {
    if (!e)
        return false;
    say(e->message, true);
    g_error_free(e);
    return true;
}
inline void on(W w, const char *signal, Action fn) {
    g_signal_connect_data(
        w, signal, G_CALLBACK(+[](W, gpointer p) {
            auto f = *static_cast<Action *>(p);
            f();
        }),
        new Action(std::move(fn)), +[](gpointer p, GClosure *) { delete static_cast<Action *>(p); },
        GConnectFlags(0));
}
inline W box(bool vertical = false) {
    return gtk_box_new(vertical ? GTK_ORIENTATION_VERTICAL : GTK_ORIENTATION_HORIZONTAL, 5);
}
inline W add(W parent, W child, bool expand = false) {
    gtk_box_pack_start(GTK_BOX(parent), child, expand, expand, 0);
    return child;
}
inline W scroll(W child) {
    W s = gtk_scrolled_window_new(nullptr, nullptr);
    gtk_container_add(GTK_CONTAINER(s), child);
    return s;
}
inline W button(W parent, const string &title, Action f) {
    W w = add(parent, gtk_button_new_with_label(title.c_str()));
    on(w, "clicked", std::move(f));
    return w;
}
inline void describe(W w, const string &title) {
    gtk_widget_set_tooltip_text(w, title.c_str());
    atk_object_set_name(gtk_widget_get_accessible(w), title.c_str());
}
inline W glyph(const char *name) { return gtk_image_new_from_icon_name(name, GTK_ICON_SIZE_BUTTON); }
inline W iconButton(W parent, const char *icon, const string &title, Action fn) {
    W w = add(parent, styled(gtk_button_new(), "flat"));
    gtk_button_set_image(GTK_BUTTON(w), glyph(icon));
    gtk_button_set_always_show_image(GTK_BUTTON(w), true);
    describe(w, title);
    on(w, "clicked", std::move(fn));
    return w;
}
inline W cluster(W parent) {
    W w = add(parent, styled(box(), "tool-group"));
    gtk_widget_set_valign(w, GTK_ALIGN_CENTER);
    gtk_box_set_spacing(GTK_BOX(w), 1);
    return w;
}
inline W historyGroup(W parent) {
    W w = styled(cluster(parent), "history-group");
    gtk_box_set_spacing(GTK_BOX(w), 0);
    return w;
}
inline W overflow(W parent, const char *title = "More", const char *icon = "open-menu-symbolic") {
    W trigger = add(parent, styled(gtk_menu_button_new(), "flat"));
    gtk_button_set_image(GTK_BUTTON(trigger), glyph(icon));
    describe(trigger, title);
    W pop = styled(gtk_popover_new(trigger), "prism-menu");
    W list = box(true);
    gtk_box_set_spacing(GTK_BOX(list), 2);
    gtk_container_set_border_width(GTK_CONTAINER(list), 7);
    gtk_container_add(GTK_CONTAINER(pop), list);
    gtk_menu_button_set_popover(GTK_MENU_BUTTON(trigger), pop);
    on(pop, "show", [list] { gtk_widget_show_all(list); });
    return list;
}
inline W item(W list, const string &label, Action fn) {
    W w = button(list, label, [=] {
        gtk_popover_popdown(GTK_POPOVER(gtk_widget_get_ancestor(list, GTK_TYPE_POPOVER)));
        fn();
    });
    gtk_label_set_xalign(GTK_LABEL(gtk_bin_get_child(GTK_BIN(w))), 0);
    return styled(w, "flat");
}
inline void divider(W list) { add(list, gtk_separator_new(GTK_ORIENTATION_HORIZONTAL)); }
inline W titleField(const char *hint, const char *icon, int width = 32) {
    W field = gtk_entry_new();
    gtk_entry_set_placeholder_text(GTK_ENTRY(field), hint);
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(field), GTK_ENTRY_ICON_PRIMARY, icon);
    gtk_entry_set_width_chars(GTK_ENTRY(field), 8);
    gtk_entry_set_max_width_chars(GTK_ENTRY(field), width);
    gtk_widget_set_hexpand(field, true);
    gtk_header_bar_set_custom_title(GTK_HEADER_BAR(header), field);
    describe(field, hint);
    return field;
}
inline W panel() {
    W row = add(body, styled(box(), "utility-strip"));
    gtk_box_reorder_child(GTK_BOX(body), row, 0);
    gtk_widget_set_no_show_all(row, true);
    return row;
}
inline void reveal(W row, bool show) {
    if (show)
        gtk_container_foreach(
            GTK_CONTAINER(row), +[](W w, gpointer) { gtk_widget_show_all(w); }, nullptr);
    gtk_widget_set_visible(row, show);
}
inline W entry(W parent, const char *hint, bool grow = true) {
    W w = add(parent, gtk_entry_new(), grow);
    gtk_entry_set_placeholder_text(GTK_ENTRY(w), hint);
    gtk_entry_set_width_chars(GTK_ENTRY(w), 10);
    atk_object_set_name(gtk_widget_get_accessible(w), hint);
    return w;
}
inline string text(W e) { return gtk_entry_get_text(GTK_ENTRY(e)); }
inline void set(W e, const string &s) { gtk_entry_set_text(GTK_ENTRY(e), s.c_str()); }
inline W combo(W parent, const vector<string> &values) {
    W w = add(parent, gtk_combo_box_text_new());
    for (auto &v : values)
        gtk_combo_box_text_append_text(GTK_COMBO_BOX_TEXT(w), v.c_str());
    gtk_combo_box_set_active(GTK_COMBO_BOX(w), 0);
    return w;
}
inline int indexOf(W w) { return gtk_combo_box_get_active(GTK_COMBO_BOX(w)); }
inline W emptyState(W parent, const char *icon, const char *title, const string &action, Action fn) {
    W area = add(parent, styled(box(true), "empty-state"), true);
    gtk_widget_set_halign(area, GTK_ALIGN_CENTER);
    gtk_widget_set_valign(area, GTK_ALIGN_CENTER);
    gtk_image_set_pixel_size(GTK_IMAGE(add(area, glyph(icon))), 80);
    W label = add(area, styled(gtk_label_new(title), "app-title"));
    gtk_label_set_line_wrap(GTK_LABEL(label), true);
    gtk_label_set_justify(GTK_LABEL(label), GTK_JUSTIFY_CENTER);
    styled(button(area, action, std::move(fn)), "suggested-action");
    return area;
}
inline bool ask(const string &message, const char *ok, bool destructive = false) {
    W d = gtk_message_dialog_new(GTK_WINDOW(window), GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION,
                                 GTK_BUTTONS_CANCEL, "%s", message.c_str());
    W confirm = gtk_dialog_add_button(GTK_DIALOG(d), ok, GTK_RESPONSE_ACCEPT);
    if (destructive)
        styled(confirm, "destructive-action");
    gtk_dialog_set_default_response(GTK_DIALOG(d), GTK_RESPONSE_CANCEL);
    gtk_widget_grab_focus(gtk_dialog_get_widget_for_response(GTK_DIALOG(d), GTK_RESPONSE_CANCEL));
    bool yes = gtk_dialog_run(GTK_DIALOG(d)) == GTK_RESPONSE_ACCEPT;
    gtk_widget_destroy(d);
    return yes;
}
inline string prompt(const string &title, string value = "", bool secret = false) {
    W d = gtk_dialog_new_with_buttons(title.c_str(), GTK_WINDOW(window), GTK_DIALOG_MODAL, "Cancel",
                                      GTK_RESPONSE_CANCEL, "OK", GTK_RESPONSE_ACCEPT, nullptr);
    W e = entry(gtk_dialog_get_content_area(GTK_DIALOG(d)), title.c_str());
    set(e, value);
    gtk_entry_set_visibility(GTK_ENTRY(e), !secret);
    gtk_entry_set_activates_default(GTK_ENTRY(e), true);
    gtk_dialog_set_default_response(GTK_DIALOG(d), GTK_RESPONSE_ACCEPT);
    gtk_widget_show_all(d);
    string result = gtk_dialog_run(GTK_DIALOG(d)) == GTK_RESPONSE_ACCEPT ? text(e) : "";
    gtk_widget_destroy(d);
    return result;
}
inline string choose(bool save = false, const string &name = "") {
    W d = gtk_file_chooser_dialog_new(save ? "Save as" : "Open", GTK_WINDOW(window),
                                      save ? GTK_FILE_CHOOSER_ACTION_SAVE : GTK_FILE_CHOOSER_ACTION_OPEN,
                                      "Cancel", GTK_RESPONSE_CANCEL, save ? "Save" : "Open",
                                      GTK_RESPONSE_ACCEPT, nullptr);
    auto c = GTK_FILE_CHOOSER(d);
    gtk_file_chooser_set_do_overwrite_confirmation(c, true);
    if (save && !name.empty())
        gtk_file_chooser_set_current_name(c, name.c_str());
    string path = gtk_dialog_run(GTK_DIALOG(d)) == GTK_RESPONSE_ACCEPT
                      ? take(gtk_file_chooser_get_filename(c))
                      : "";
    gtk_widget_destroy(d);
    return path;
}
inline string state(const string &name) {
    string dir = string(g_get_user_state_dir()) + "/tidelight";
    g_mkdir_with_parents(dir.c_str(), 0700);
    return dir + "/" + name;
}
inline bool store(const string &path, const string &data) {
    GError *e = nullptr;
    g_file_set_contents_full(path.c_str(), data.data(), data.size(), G_FILE_SET_CONTENTS_CONSISTENT,
                             0600, &e);
    return !failed(e);
}
inline string readState(const string &path) {
    char *p = nullptr;
    g_file_get_contents(path.c_str(), &p, nullptr, nullptr);
    return take(p);
}
inline void launch(vector<string> args) {
    vector<char *> argv;
    for (auto &a : args)
        argv.push_back(a.data());
    argv.push_back(nullptr);
    GError *e = nullptr;
    g_spawn_async(nullptr, argv.data(), nullptr, G_SPAWN_SEARCH_PATH, nullptr, nullptr, nullptr, &e);
    failed(e);
}
struct Binding {
    guint key;
    GdkModifierType mods;
    Action fn;
};
inline vector<Binding> keys;
inline void bindKey(const string &spec, Action f) {
    Binding b{};
    gtk_accelerator_parse(spec.c_str(), &b.key, &b.mods);
    b.fn = std::move(f);
    if (b.key)
        keys.push_back(b);
}
inline void appearance(GSettings *settings, const char *, gpointer) {
    auto context = gtk_widget_get_style_context(window);
    for (auto name : {"contrast", "dim", "still"}) {
        auto style = string("tide-") + name;
        if (g_settings_get_boolean(settings, name))
            gtk_style_context_add_class(context, style.c_str());
        else
            gtk_style_context_remove_class(context, style.c_str());
    }
}
inline void updateTheme(GtkSettings *settings, GParamSpec *, gpointer data) {
    auto provider = GTK_STYLE_PROVIDER(data);
    auto screen = gdk_screen_get_default();
    gtk_style_context_remove_provider_for_screen(screen, provider);
    char *name = nullptr;
    g_object_get(settings, "gtk-theme-name", &name, nullptr);
    auto theme = take(name);
    if (theme == "Tidelight" || theme == "Tidelight-Light")
        gtk_style_context_add_provider_for_screen(screen, provider,
                                                  GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
}
inline void init(const char *title, const char *icon, int width = 930, int height = 590) {
    string id = string("tidelight-") + icon;
    g_set_prgname(id == "tidelight-notes" ? "tidelight-editor" : id.c_str());
    g_set_application_name(title);
    gtk_init(nullptr, nullptr);
    auto css = gtk_css_provider_new();
    GError *error = nullptr;
    if (gtk_css_provider_load_from_path(css, "/usr/share/tidelight/desktop-apps.css", &error)) {
        auto settings = gtk_settings_get_default();
        g_signal_connect(settings, "notify::gtk-theme-name", G_CALLBACK(updateTheme), css);
        updateTheme(settings, nullptr, css);
    } else {
        g_warning("%s", error->message);
        g_error_free(error);
        g_object_unref(css);
    }
    window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_icon_name(GTK_WINDOW(window), id.c_str());
    gtk_window_set_title(GTK_WINDOW(window), title);
    auto display = gdk_display_get_default();
    auto monitor = gdk_display_get_primary_monitor(display);
    if (!monitor)
        monitor = gdk_display_get_monitor(display, 0);
    if (monitor) {
        GdkRectangle area;
        gdk_monitor_get_workarea(monitor, &area);
        width = std::min(width, std::max(320, area.width - 32));
        height = std::min(height, std::max(280, area.height - 188));
    }
    gtk_window_set_default_size(GTK_WINDOW(window), width, height);
    gtk_window_set_position(GTK_WINDOW(window), GTK_WIN_POS_CENTER);
    header = gtk_header_bar_new();
    gtk_header_bar_set_has_subtitle(GTK_HEADER_BAR(header), false);
    gtk_header_bar_set_title(GTK_HEADER_BAR(header), title);
    gtk_header_bar_set_show_close_button(GTK_HEADER_BAR(header), true);
    gtk_window_set_titlebar(GTK_WINDOW(window), header);
    for (auto s : {"tidelight-app", "workspace"})
        gtk_style_context_add_class(gtk_widget_get_style_context(window), s);
    auto settings = g_settings_new("org.tidelight.glass");
    appearance(settings, nullptr, nullptr);
    g_signal_connect_object(settings, "changed", G_CALLBACK(appearance), window, G_CONNECT_DEFAULT);
    g_object_set_data_full(G_OBJECT(window), "appearance", settings, g_object_unref);
    body = box(true);
    gtk_box_set_spacing(GTK_BOX(body), 0);
    gtk_container_add(GTK_CONTAINER(window), body);
    tools = styled(box(), "tools");
    trailing = styled(box(), "tools");
    gtk_header_bar_pack_start(GTK_HEADER_BAR(header), tools);
    gtk_header_bar_pack_end(GTK_HEADER_BAR(header), trailing);
    status = styled(styled(gtk_label_new(""), "muted"), "status-line");
    gtk_widget_set_no_show_all(status, true);
    gtk_label_set_xalign(GTK_LABEL(status), 0);
    gtk_label_set_ellipsize(GTK_LABEL(status), PANGO_ELLIPSIZE_MIDDLE);
    gtk_box_pack_end(GTK_BOX(body), status, false, false, 0);
    on(window, "destroy", [] { gtk_main_quit(); });
    g_signal_connect(window, "key-press-event", G_CALLBACK(+[](W, GdkEventKey *e, gpointer) -> gboolean {
                         for (auto &b : keys)
                             if (gdk_keyval_to_lower(e->keyval) == b.key &&
                                 (e->state & gtk_accelerator_get_default_mod_mask()) == b.mods) {
                                 auto f = b.fn;
                                 f();
                                 return true;
                             }
                         return false;
                     }),
                     nullptr);
}
inline void notebook() {
    tabs = add(body, gtk_notebook_new(), true);
    gtk_notebook_set_scrollable(GTK_NOTEBOOK(tabs), true);
    gtk_notebook_set_show_border(GTK_NOTEBOOK(tabs), false);
    gtk_notebook_set_show_tabs(GTK_NOTEBOOK(tabs), false);
    auto update = +[](GtkNotebook *n, W, guint, gpointer) {
        gtk_notebook_set_show_tabs(n, gtk_notebook_get_n_pages(n) > 1);
    };
    for (auto signal : {"page-added", "page-removed"})
        g_signal_connect(tabs, signal, G_CALLBACK(update), nullptr);
    for (int shift : {1, -1})
        bindKey(shift > 0 ? "<Ctrl>Page_Down" : "<Ctrl>Page_Up", [=] {
            auto n = GTK_NOTEBOOK(tabs);
            int size = gtk_notebook_get_n_pages(n);
            if (size)
                gtk_notebook_set_current_page(n,
                                              (gtk_notebook_get_current_page(n) + size + shift) % size);
        });
}
inline W current() {
    auto n = GTK_NOTEBOOK(tabs);
    return gtk_notebook_get_nth_page(n, gtk_notebook_get_current_page(n));
}
inline void closeTab();
inline void tabTitle(W page, const string &title) {
    auto label = GTK_LABEL(g_object_get_data(G_OBJECT(page), "tab-title"));
    gtk_label_set_text(label, title.c_str());
    gtk_widget_set_tooltip_text(GTK_WIDGET(label), title.c_str());
}
inline void append(W page, const string &title) {
    gtk_widget_show_all(page);
    auto n = GTK_NOTEBOOK(tabs);
    W row = box(), label = add(row, gtk_label_new(title.c_str()), true);
    gtk_label_set_ellipsize(GTK_LABEL(label), PANGO_ELLIPSIZE_END);
    gtk_label_set_max_width_chars(GTK_LABEL(label), 22);
    g_object_set_data(G_OBJECT(page), "tab-title", label);
    iconButton(row, "window-close-symbolic", "Close tab", [=] {
        gtk_notebook_set_current_page(n, gtk_notebook_page_num(n, page));
        if (closePage)
            closePage();
        else
            closeTab();
    });
    gtk_widget_show_all(row);
    int i = gtk_notebook_append_page(n, page, row);
    gtk_notebook_set_tab_reorderable(n, page, true);
    gtk_container_child_set(GTK_CONTAINER(tabs), page, "tab-expand", true, nullptr);
    gtk_notebook_set_current_page(n, i);
}
inline void closeTab() {
    auto n = GTK_NOTEBOOK(tabs);
    if (gtk_notebook_get_n_pages(n) == 1)
        gtk_window_close(GTK_WINDOW(window));
    else
        gtk_notebook_remove_page(n, gtk_notebook_get_current_page(n));
}
// Each native app owns one main window. The shell watches the menu for
// the foreground process. Keep shortcuts and menu activation on the same callbacks.
inline GMenu *commands = g_menu_new();
inline GSimpleActionGroup *actions = g_simple_action_group_new();
inline void command(const char *group, const string &label, Action fn, string shortcut = "") {
    auto id = "cmd" + std::to_string(g_menu_model_get_n_items(G_MENU_MODEL(commands)));
    auto action = g_simple_action_new(id.c_str(), nullptr);
    g_signal_connect_data(
        action, "activate", G_CALLBACK(+[](GSimpleAction *, GVariant *, gpointer data) {
            if (gtk_window_is_active(GTK_WINDOW(window)) && !gtk_grab_get_current()) {
                auto invoke = *static_cast<Action *>(data);
                invoke();
            }
        }),
        new Action(std::move(fn)),
        +[](gpointer data, GClosure *) { delete static_cast<Action *>(data); }, GConnectFlags(0));
    g_action_map_add_action(G_ACTION_MAP(actions), G_ACTION(action));
    g_object_unref(action);
    auto entry = g_menu_item_new(label.c_str(), id.c_str());
    g_menu_item_set_attribute(entry, "group", "s", group);
    if (!shortcut.empty()) {
        guint key;
        GdkModifierType mods;
        gtk_accelerator_parse(shortcut.c_str(), &key, &mods);
        if (key) {
            auto text = take(gtk_accelerator_get_label(key, mods));
            g_menu_item_set_attribute(entry, "shortcut", "s", text.c_str());
        }
    }
    g_menu_append_item(commands, entry);
    g_object_unref(entry);
}
inline void publishMenu() {
    auto bus = g_bus_get_sync(G_BUS_TYPE_SESSION, nullptr, nullptr);
    if (!bus)
        return;
    auto name = "org.tidelight.Menu.p" + std::to_string(getpid());
    g_dbus_connection_export_action_group(bus, "/Actions", G_ACTION_GROUP(actions), nullptr);
    g_dbus_connection_export_menu_model(bus, "/Menu", G_MENU_MODEL(commands), nullptr);
    g_bus_own_name_on_connection(bus, name.c_str(), G_BUS_NAME_OWNER_FLAGS_NONE, nullptr, nullptr,
                                 nullptr, nullptr);
    g_object_unref(bus);
}
inline int run() {
    publishMenu();
    gtk_widget_show_all(window);
    gtk_main();
    return 0;
}
