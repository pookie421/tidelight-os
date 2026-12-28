#include "ui.hpp"
#include <vte/vte.h>
GKeyFile *config = g_key_file_new();
W profiles, searchBox, searchPanel, preferences;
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
    styled(widget, "terminal-screen");
    auto colors = [=] {
        auto c = gtk_widget_get_style_context(widget);
        GdkRGBA ink{}, paper{};
        if (gtk_style_context_lookup_color(c, "tide_ink", &ink) &&
            gtk_style_context_lookup_color(c, "tide_field", &paper))
            vte_terminal_set_colors(t, &ink, &paper, nullptr, 0);
        else
            vte_terminal_set_default_colors(t);
    };
    on(widget, "style-updated", colors);
    colors();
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
            tabTitle(
                row,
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
        {"Find",
         [] {
             reveal(searchPanel, true);
             gtk_widget_grab_focus(searchBox);
         }},
        {"Close",
         [] {
             if (gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 1 ||
                 g_object_get_data(G_OBJECT(term()), "exited") ||
                 ask("Close this terminal and its running programs?", "Close terminal", true))
                 closeTab();
         }},
        {"Window", [] { launch({"tidelight-terminal"}); }}};
    static const auto shortcutStart = keys.size();
    if (edit)
        keys.resize(shortcutStart);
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
        } else if (name == "New")
            iconButton(tools, "list-add-symbolic", "New tab", action);
        else if (name == "Find")
            iconButton(trailing, "edit-find-symbolic", "Search scrollback", action);
        else if (name == "Copy" || name == "Paste")
            item(preferences, name, action);
        else if (name == "Close") {
            closePage = action;
            item(preferences, "Close tab", action);
        } else
            item(preferences, "New window", action);
        if (!edit)
            command(name == "Copy" || name == "Paste" || name == "Find" ? "Edit" : "File",
                    name == "New"      ? "New tab"
                    : name == "Window" ? "New window"
                    : name == "Close"  ? "Close tab"
                                       : name,
                    action);
        bindKey(key, action);
    }
}
int main(int argc, char **argv) {
    init("Terminal", "terminal");
    notebook();
    g_key_file_load_from_file(config, state("terminal.ini").c_str(), G_KEY_FILE_NONE, nullptr);
    W row = preferences = overflow(trailing, "Terminal options");
    add(row, styled(gtk_label_new("Profile for new tabs"), "section-title"));
    profiles = combo(row, {"Default"});
    auto groups = g_key_file_get_groups(config, nullptr);
    for (int i = 0; groups[i]; i++)
        if (string(groups[i]) != "Keys" && string(groups[i]) != "Default")
            gtk_combo_box_text_append_text(GTK_COMBO_BOX_TEXT(profiles), groups[i]);
    g_strfreev(groups);
    item(row, "Add profile…", [] {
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
    item(row, "Choose font…", [] {
        W d = gtk_font_chooser_dialog_new("Terminal font", GTK_WINDOW(window));
        if (gtk_dialog_run(GTK_DIALOG(d)) == GTK_RESPONSE_OK) {
            auto value = take(gtk_font_chooser_get_font(GTK_FONT_CHOOSER(d)));
            saveSetting(profile(), "Font", value);
            font(term(), value);
        }
        gtk_widget_destroy(d);
    });
    auto zoom = cluster(row);
    for (int delta : {-1, 0, 1})
        button(zoom,
               delta < 0 ? "−"
               : delta   ? "+"
                         : "100%",
               [=] {
                   vte_terminal_set_font_scale(
                       term(), delta
                                   ? std::clamp(vte_terminal_get_font_scale(term()) + delta * .1, .5, 3.)
                                   : 1.);
               });
    divider(row);
    searchPanel = panel();
    searchBox = entry(searchPanel, "Search scrollback");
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
    button(searchPanel, "Next", find);
    iconButton(searchPanel, "window-close-symbolic", "Dismiss search", [] {
        reveal(searchPanel, false);
        gtk_widget_grab_focus(GTK_WIDGET(term()));
    });
    shortcuts(false);
    item(row, "Keyboard shortcuts…", [] { shortcuts(true); });
    g_signal_connect(
        window, "delete-event", G_CALLBACK(+[](W, GdkEvent *, gpointer) -> gboolean {
            for (int i = 0; W page = gtk_notebook_get_nth_page(GTK_NOTEBOOK(tabs), i); i++)
                if (!g_object_get_data(G_OBJECT(g_object_get_data(G_OBJECT(page), "term")), "exited"))
                    return !ask("Close all terminals and running programs?", "Close all", true);
            return false;
        }),
        nullptr);
    if (argc == 3 && string(argv[1]) == "--directory")
        session(nullptr, argv[2]);
    else if (argc > 2 && string(argv[1]) == "-x")
        session(argv + 2);
    else
        session();

    return run();
}
