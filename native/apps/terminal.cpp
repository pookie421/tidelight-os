#include "ui.hpp"
#include <vte/vte.h>
GKeyFile *config = g_key_file_new();
W profiles, searchBox;
string profile() { return take(gtk_combo_box_text_get_active_text(GTK_COMBO_BOX_TEXT(profiles))); }
string setting(string group, string key, string fallback) {
    auto value = take(g_key_file_get_string(config, group.c_str(), key.c_str(), nullptr));
    return value.empty() ? fallback : value;
}
void saveSetting(string group, string key, string value) {
    g_key_file_set_string(config, group.c_str(), key.c_str(), value.c_str());
    store(state("terminal.ini"), take(g_key_file_to_data(config, nullptr, nullptr)));
}
VteTerminal *term() { return VTE_TERMINAL(g_object_get_data(G_OBJECT(current()), "term")); }
void font(VteTerminal *t, string spec) {
    auto desc = pango_font_description_from_string(spec.c_str());
    vte_terminal_set_font(t, desc);
    pango_font_description_free(desc);
}
void session(char **command = nullptr, const char *dir = g_get_home_dir()) {
    W row = box(), widget = add(row, vte_terminal_new(), true);
    auto t = VTE_TERMINAL(widget);
    g_object_set_data(G_OBJECT(row), "term", t);
    add(row,
        gtk_scrollbar_new(GTK_ORIENTATION_VERTICAL, gtk_scrollable_get_vadjustment(GTK_SCROLLABLE(t))));
    string group = profile();
    append(row, group);
    font(t, setting(group, "Font", "Monospace 11"));
    vte_terminal_set_scrollback_lines(t, 30000);
    vte_terminal_set_scroll_on_keystroke(t, true);
    vte_terminal_search_set_wrap_around(t, true);
    on(widget, "window-title-changed", [=] {
        auto title = vte_terminal_get_window_title(t);
        if (title && gtk_notebook_page_num(GTK_NOTEBOOK(tabs), row) >= 0)
            gtk_notebook_set_tab_label_text(
                GTK_NOTEBOOK(tabs), row,
                take(g_utf8_substring(title, 0, std::min<glong>(30, g_utf8_strlen(title, -1)))).c_str());
    });
    g_signal_connect(widget, "child-exited", G_CALLBACK(+[](W w, int code, gpointer) {
                         g_object_set_data(G_OBJECT(w), "exited", GINT_TO_POINTER(1));
                         say("Session ended • status " + std::to_string(code));
                     }),
                     nullptr);
    string shell = setting(group, "Shell", take(vte_get_user_shell()));
    if (shell.empty())
        shell = "/bin/sh";
    char *args[] = {shell.data(), nullptr};
    vte_terminal_spawn_async(
        t, VTE_PTY_DEFAULT, dir, command ? command : args, nullptr, G_SPAWN_SEARCH_PATH, nullptr,
        nullptr, nullptr, -1, nullptr,
        +[](VteTerminal *, GPid, GError *e, gpointer) {
            if (e)
                say(e->message);
        },
        nullptr);
    gtk_widget_grab_focus(widget);
}
void shortcuts(bool edit) {
    vector<std::pair<string, Action>> commands = {
        {"New", [] { session(); }},
        {"Copy", [] { vte_terminal_copy_clipboard_format(term(), VTE_FORMAT_TEXT); }},
        {"Paste", [] { vte_terminal_paste_clipboard(term()); }},
        {"Find", [] { gtk_widget_grab_focus(searchBox); }},
        {"Close",
         [] {
             if (gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 1 ||
                 g_object_get_data(G_OBJECT(term()), "exited") ||
                 ask("Close this terminal and its running programs?"))
                 closeTab();
         }},
        {"Window", [] { launch({"tidelight-terminal"}); }}};
    keys.clear();
    int i = 0;
    for (auto &[name, action] : commands) {
        string key = setting("Keys", name, string("<Ctrl><Shift>") + "tcvfwn"[i++]);
        if (edit) {
            auto spec = prompt(name + " shortcut (GTK accelerator)", key);
            guint k = 0;
            GdkModifierType m{};
            gtk_accelerator_parse(spec.c_str(), &k, &m);
            if (k && gtk_accelerator_valid(k, m)) {
                saveSetting("Keys", name, spec);
                key = spec;
            } else if (!spec.empty())
                say("Invalid shortcut for " + name);
        } else
            button(tools, name, action);
        bindKey(key, action);
    }
}
int main(int argc, char **argv) {
    init("Terminal", "terminal");
    notebook();
    g_key_file_load_from_file(config, state("terminal.ini").c_str(), G_KEY_FILE_NONE, nullptr);
    W row = add(body, box());
    profiles = combo(row, {"Default"});
    auto groups = g_key_file_get_groups(config, nullptr);
    for (int i = 0; groups[i]; i++)
        if (string(groups[i]) != "Keys" && string(groups[i]) != "Default")
            gtk_combo_box_text_append_text(GTK_COMBO_BOX_TEXT(profiles), groups[i]);
    g_strfreev(groups);
    button(row, "Add profile", [] {
        string name = prompt("Profile name");
        if (name.empty() || name == "Keys" || name.find_first_of("[]\r\n") != string::npos ||
            g_key_file_has_group(config, name.c_str()) || name == "Default")
            return;
        auto shell = prompt("Shell executable", "/bin/bash");
        if (!g_path_is_absolute(shell.c_str()) ||
            !g_file_test(shell.c_str(), G_FILE_TEST_IS_EXECUTABLE)) {
            say("Choose an executable shell path");
            return;
        }
        saveSetting(name, "Shell", shell);
        gtk_combo_box_text_append_text(GTK_COMBO_BOX_TEXT(profiles), name.c_str());
        gtk_combo_box_set_active(
            GTK_COMBO_BOX(profiles),
            gtk_tree_model_iter_n_children(gtk_combo_box_get_model(GTK_COMBO_BOX(profiles)), nullptr) -
                1);
        session();
    });
    button(row, "Font", [] {
        W d = gtk_font_chooser_dialog_new("Terminal font", GTK_WINDOW(window));
        if (gtk_dialog_run(GTK_DIALOG(d)) == GTK_RESPONSE_OK) {
            auto value = take(gtk_font_chooser_get_font(GTK_FONT_CHOOSER(d)));
            saveSetting(profile(), "Font", value);
            font(term(), value);
        }
        gtk_widget_destroy(d);
    });
    for (int delta : {-1, 0, 1})
        button(row,
               delta < 0 ? "−"
               : delta   ? "+"
                         : "100%",
               [=] {
                   vte_terminal_set_font_scale(
                       term(), delta
                                   ? std::clamp(vte_terminal_get_font_scale(term()) + delta * .1, .5, 3.)
                                   : 1.);
               });
    searchBox = entry(row, "Search scrollback");
    auto find = [] {
        auto pattern = take(g_regex_escape_string(text(searchBox).c_str(), -1));
        if (pattern.empty())
            return;
        GError *e = nullptr;
        auto regex = vte_regex_new_for_search(pattern.c_str(), -1, VTE_REGEX_FLAGS_DEFAULT | 0x00000400u,
                                              &e); // PCRE2_MULTILINE
        if (failed(e))
            return;
        vte_terminal_search_set_regex(term(), regex, 0);
        vte_regex_unref(regex);
        if (!vte_terminal_search_find_next(term()))
            say("No match");
    };
    on(searchBox, "activate", find);
    button(row, "Next", find);
    shortcuts(false);
    button(tools, "Shortcuts", [] { shortcuts(true); });
    g_signal_connect(
        window, "delete-event", G_CALLBACK(+[](W, GdkEvent *, gpointer) -> gboolean {
            for (int i = 0; W page = gtk_notebook_get_nth_page(GTK_NOTEBOOK(tabs), i); i++)
                if (!g_object_get_data(G_OBJECT(g_object_get_data(G_OBJECT(page), "term")), "exited"))
                    return !ask("Close all terminals and running programs?");
            return false;
        }),
        nullptr);
    if (argc == 3 && string(argv[1]) == "--directory")
        session(nullptr, argv[2]);
    else if (argc > 2 && string(argv[1]) == "-x")
        session(argv + 2);
    else
        session();
    say("Choose a profile, then New • Ctrl+Shift+T opens a tab");
    return run();
}
