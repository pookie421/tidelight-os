#pragma once
#include <gtk/gtk.h>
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
inline W window, body, tools, status, tabs;
inline string take(char *s) {
    string value = s ? s : "";
    g_free(s);
    return value;
}
inline void say(const string &msg) { gtk_label_set_text(GTK_LABEL(status), msg.c_str()); }
inline bool failed(GError *e) {
    if (!e)
        return false;
    say(e->message);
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
inline W entry(W parent, const char *hint, bool grow = true) {
    W w = add(parent, gtk_entry_new(), grow);
    gtk_entry_set_placeholder_text(GTK_ENTRY(w), hint);
    gtk_entry_set_width_chars(GTK_ENTRY(w), 10);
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
inline bool ask(const string &message, const char *ok = "Continue") {
    W d = gtk_message_dialog_new(GTK_WINDOW(window), GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION,
                                 GTK_BUTTONS_CANCEL, "%s", message.c_str());
    gtk_dialog_add_button(GTK_DIALOG(d), ok, GTK_RESPONSE_ACCEPT);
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
inline void init(const char *title, const char *icon, int width = 930, int height = 590) {
    string id = string("tidelight-") + icon;
    g_set_prgname(id == "tidelight-notes" ? "tidelight-editor" : id.c_str());
    g_set_application_name(title);
    gtk_init(nullptr, nullptr);
    window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_icon_name(GTK_WINDOW(window), id.c_str());
    gtk_window_set_title(GTK_WINDOW(window), title);
    gtk_window_set_default_size(GTK_WINDOW(window), width, height);
    W header = gtk_header_bar_new();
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
    gtk_container_set_border_width(GTK_CONTAINER(body), 10);
    gtk_container_add(GTK_CONTAINER(window), body);
    tools = add(body, box());
    status = gtk_label_new("");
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
}
inline W current() {
    auto n = GTK_NOTEBOOK(tabs);
    return gtk_notebook_get_nth_page(n, gtk_notebook_get_current_page(n));
}
inline void append(W page, const string &title) {
    gtk_widget_show_all(page);
    auto n = GTK_NOTEBOOK(tabs);
    int i = gtk_notebook_append_page(n, page, gtk_label_new(title.c_str()));
    gtk_notebook_set_current_page(n, i);
}
inline void closeTab() {
    auto n = GTK_NOTEBOOK(tabs);
    if (gtk_notebook_get_n_pages(n) == 1)
        gtk_window_close(GTK_WINDOW(window));
    else
        gtk_notebook_remove_page(n, gtk_notebook_get_current_page(n));
}
inline int run() {
    gtk_widget_show_all(window);
    gtk_main();
    return 0;
}
