#include "ui.hpp"
#include <webkit2/webkit2.h>
#include <fstream>
#include <deque>
WebKitWebContext *context;
W address, downloads, downloadRows, cookies, tracking;
bool ephemeral = false;
W backButton, forwardButton, reloadButton, star;
WebKitWebView *browser(W page) {
    return WEBKIT_WEB_VIEW(gtk_stack_get_child_by_name(GTK_STACK(page), "view"));
}
WebKitWebView *view() { return browser(current()); }
bool allowed(string uri) {
    return uri.rfind("https://", 0) == 0 || uri.rfind("http://", 0) == 0 ||
           uri.rfind("file:///", 0) == 0 || uri == "about:blank";
}
void remember(string file, const char *uri) {
    if (ephemeral || !uri || !allowed(uri) || string(uri) == "about:blank")
        return;
    std::ofstream stream(state(file), std::ios::app);
    stream << uri << "\n";
    if (!stream)
        say("Could not save " + file);
}
void library(string file) {
    if (ephemeral) {
        say("History and bookmarks are disabled in private windows");
        return;
    }
    W dialog = gtk_dialog_new_with_buttons(file.c_str(), GTK_WINDOW(window), GTK_DIALOG_MODAL, "Clear",
                                           GTK_RESPONSE_REJECT, "Close", GTK_RESPONSE_CLOSE, nullptr);
    gtk_window_set_default_size(GTK_WINDOW(dialog), 620, 430);
    W list = box(true);
    add(gtk_dialog_get_content_area(GTK_DIALOG(dialog)), scroll(list), true);
    std::ifstream in(state(file));
    std::deque<string> entries;
    for (string url; std::getline(in, url);)
        if (allowed(url)) {
            entries.push_front(url);
            if (entries.size() > 500)
                entries.pop_back();
        }
    for (auto &url : entries) {
        W b = button(list, url, [=] {
            webkit_web_view_load_uri(view(), url.c_str());
            gtk_dialog_response(GTK_DIALOG(dialog), GTK_RESPONSE_CLOSE);
        });
        gtk_label_set_ellipsize(GTK_LABEL(gtk_bin_get_child(GTK_BIN(b))), PANGO_ELLIPSIZE_END);
    }
    if (entries.empty())
        add(list, styled(gtk_label_new(("No " + file + " yet").c_str()), "muted"));
    gtk_widget_show_all(dialog);
    int result = gtk_dialog_run(GTK_DIALOG(dialog));
    gtk_widget_destroy(dialog);
    if (result == GTK_RESPONSE_REJECT && ask("Clear " + file + "?", "Clear", true))
        store(state(file), "");
}
void refreshBar(WebKitWebView *v, bool updateURL) {
    auto raw = webkit_web_view_get_uri(v);
    string uri = raw ? raw : "";
    bool start = uri.empty() || uri == "about:blank";
    bool loading = webkit_web_view_is_loading(v);
    if (updateURL)
        set(address, start ? "" : uri);
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(address), GTK_ENTRY_ICON_PRIMARY,
                                      ephemeral                       ? "user-not-tracked-symbolic"
                                      : uri.rfind("https://", 0) == 0 ? "channel-secure-symbolic"
                                                                      : "edit-find-symbolic");
    auto style = gtk_widget_get_style_context(address);
    if (loading)
        gtk_style_context_add_class(style, "loading");
    else
        gtk_style_context_remove_class(style, "loading");
    gtk_entry_set_progress_fraction(GTK_ENTRY(address),
                                    loading ? webkit_web_view_get_estimated_load_progress(v) : 0);
    gtk_widget_set_sensitive(backButton, webkit_web_view_can_go_back(v));
    gtk_widget_set_sensitive(forwardButton, webkit_web_view_can_go_forward(v));
    gtk_widget_set_sensitive(reloadButton, !start || loading);
    gtk_image_set_from_icon_name(GTK_IMAGE(gtk_button_get_image(GTK_BUTTON(reloadButton))),
                                 loading ? "process-stop-symbolic" : "view-refresh-symbolic",
                                 GTK_ICON_SIZE_BUTTON);
    describe(reloadButton, loading ? "Stop loading" : "Reload");
    if (star)
        gtk_widget_set_sensitive(star, !start);
}
void syncAddress(WebKitWebView *v) {
    auto page = gtk_widget_get_parent(GTK_WIDGET(v));
    if (!page)
        return;
    auto raw = webkit_web_view_get_uri(v);
    if (raw && string(raw) != "about:blank")
        gtk_stack_set_visible_child_name(GTK_STACK(page), "view");
    if (page == current())
        refreshBar(v, true);
}
W startPage(W &search) {
    W pane = styled(box(true), "start-page");
    gtk_widget_set_valign(pane, GTK_ALIGN_CENTER);
    gtk_widget_set_halign(pane, GTK_ALIGN_CENTER);
    gtk_box_set_spacing(GTK_BOX(pane), 16);
    W mark = add(pane, glyph("tidelight-web"));
    gtk_image_set_pixel_size(GTK_IMAGE(mark), 84);
    add(pane, styled(gtk_label_new(ephemeral ? "Private Browsing" : "Tidelight Web"), "app-title"));
    search = styled(entry(pane, "Search DuckDuckGo or enter a website"), "start-search");
    gtk_entry_set_width_chars(GTK_ENTRY(search), 40);
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(search), GTK_ENTRY_ICON_PRIMARY, "edit-find-symbolic");
    on(search, "activate", [=] {
        set(address, text(search));
        g_signal_emit_by_name(address, "activate");
    });
    if (ephemeral)
        add(pane, styled(gtk_label_new("History stays off. Downloads remain on this device."), "muted"));
    else {
        W links = add(pane, box());
        gtk_widget_set_halign(links, GTK_ALIGN_CENTER);
        for (string name : {"Bookmarks", "History"})
            styled(button(links, name, [=] { library(name); }), "flat");
        styled(button(links, "Downloads", [] { gtk_widget_show_all(downloads); }), "flat");
    }
    return pane;
}
void newTab(string uri = "about:blank") {
    W w = webkit_web_view_new_with_context(context);
    auto v = WEBKIT_WEB_VIEW(w);
    W page = gtk_stack_new(), search = nullptr;
    gtk_stack_add_named(GTK_STACK(page), w, "view");
    if (uri == "about:blank") {
        gtk_stack_add_named(GTK_STACK(page), startPage(search), "start");
    }
    append(page, "New tab");
    if (uri == "about:blank")
        gtk_stack_set_visible_child_name(GTK_STACK(page), "start");
    for (auto property : {"notify::is-loading", "notify::estimated-load-progress"})
        g_signal_connect(v, property, G_CALLBACK(+[](WebKitWebView *v, GParamSpec *, gpointer) {
                             if (gtk_widget_get_parent(GTK_WIDGET(v)) == current())
                                 refreshBar(v, false);
                         }),
                         nullptr);
    g_signal_connect(
        v, "notify::title", G_CALLBACK(+[](WebKitWebView *v, GParamSpec *, gpointer) {
            auto s = webkit_web_view_get_title(v);
            if (s && gtk_widget_get_parent(GTK_WIDGET(v)))
                tabTitle(
                    gtk_widget_get_parent(GTK_WIDGET(v)),
                    take(g_utf8_substring(s, 0, std::min<glong>(24, g_utf8_strlen(s, -1)))).c_str());
        }),
        nullptr);
    g_signal_connect(v, "load-changed",
                     G_CALLBACK(+[](WebKitWebView *v, WebKitLoadEvent event, gpointer) {
                         if (event == WEBKIT_LOAD_COMMITTED) {
                             syncAddress(v);
                             remember("History", webkit_web_view_get_uri(v));
                         }
                     }),
                     nullptr);
    g_signal_connect(v, "notify::uri",
                     G_CALLBACK(+[](WebKitWebView *v, GParamSpec *, gpointer) { syncAddress(v); }),
                     nullptr);
    g_signal_connect(v, "permission-request",
                     G_CALLBACK(+[](WebKitWebView *v, WebKitPermissionRequest *r, gpointer) -> gboolean {
                         auto uri = webkit_web_view_get_uri(v);
                         string origin = uri ? uri : "";
                         string type;
                         if (WEBKIT_IS_GEOLOCATION_PERMISSION_REQUEST(r))
                             type = "location";
                         if (WEBKIT_IS_NOTIFICATION_PERMISSION_REQUEST(r))
                             type = "notifications";
                         if (WEBKIT_IS_USER_MEDIA_PERMISSION_REQUEST(r)) {
                             auto media = WEBKIT_USER_MEDIA_PERMISSION_REQUEST(r);
                             if (webkit_user_media_permission_is_for_audio_device(media))
                                 type += " microphone";
                             if (webkit_user_media_permission_is_for_video_device(media))
                                 type += " camera";
                             if (webkit_user_media_permission_is_for_display_device(media))
                                 type.clear();
                         }
                         // Some requests lack a frame origin. Explicitly cover embedded content.
                         bool allow = false;
                         if (!type.empty() && origin.rfind("https://", 0) == 0 && v == view()) {
                             auto parsed = g_uri_parse(origin.c_str(), G_URI_FLAGS_NONE, nullptr);
                             if (parsed && g_uri_get_host(parsed)) {
                                 string host = g_uri_get_host(parsed);
                                 if (g_uri_get_port(parsed) > 0)
                                     host += ":" + std::to_string(g_uri_get_port(parsed));
                                 g_object_ref(v);
                                 g_object_ref(r);
                                 allow =
                                     ask("Allow " + type + " for this request on " + host +
                                             "? Embedded content on this page may be requesting access.",
                                         "Allow once");
                                 allow = allow && v == view() && webkit_web_view_get_uri(v) &&
                                         origin == webkit_web_view_get_uri(v);
                                 if (allow)
                                     webkit_permission_request_allow(r);
                                 else
                                     webkit_permission_request_deny(r);
                                 g_object_unref(r);
                                 g_object_unref(v);
                                 g_uri_unref(parsed);
                                 return true;
                             }
                             if (parsed)
                                 g_uri_unref(parsed);
                         }
                         webkit_permission_request_deny(r);
                         say(string("Blocked site permission • ") + G_OBJECT_TYPE_NAME(r));
                         return true;
                     }),
                     nullptr);
    g_signal_connect(
        v, "load-failed-with-tls-errors",
        G_CALLBACK(+[](WebKitWebView *v, const char *uri, GTlsCertificate *, GTlsCertificateFlags,
                       gpointer) -> gboolean {
            webkit_web_view_load_html(
                v, "<h1>Connection blocked</h1><p>The certificate could not be verified.</p>", nullptr);
            say(string("Invalid TLS certificate • ") + uri);
            return true;
        }),
        nullptr);
    g_signal_connect(v, "decide-policy",
                     G_CALLBACK(+[](WebKitWebView *, WebKitPolicyDecision *decision,
                                    WebKitPolicyDecisionType kind, gpointer) -> gboolean {
                         if (kind == WEBKIT_POLICY_DECISION_TYPE_RESPONSE) {
                             auto r = WEBKIT_RESPONSE_POLICY_DECISION(decision);
                             if (!webkit_response_policy_decision_is_mime_type_supported(r)) {
                                 webkit_policy_decision_download(decision);
                                 return true;
                             }
                             return false;
                         }
                         auto a = webkit_navigation_policy_decision_get_navigation_action(
                             WEBKIT_NAVIGATION_POLICY_DECISION(decision));
                         string url =
                             webkit_uri_request_get_uri(webkit_navigation_action_get_request(a));
                         if (kind == WEBKIT_POLICY_DECISION_TYPE_NEW_WINDOW_ACTION) {
                             webkit_policy_decision_ignore(decision);
                             if (webkit_navigation_action_is_user_gesture(a) &&
                                 (url.rfind("https://", 0) == 0 || url.rfind("http://", 0) == 0))
                                 newTab(url);
                             return true;
                         }
                         return false;
                     }),
                     nullptr);
    if (uri == "about:blank")
        refreshBar(v, true);
    else if (allowed(uri))
        webkit_web_view_load_uri(v, uri.c_str());
    else
        say("Use an HTTP, HTTPS or local file URL");
    gtk_widget_grab_focus(search ? search : address);
}
void download(WebKitWebContext *, WebKitDownload *d, gpointer) {
    g_signal_connect(
        d, "decide-destination",
        G_CALLBACK(+[](WebKitDownload *d, const char *suggestion, gpointer) -> gboolean {
            auto name = take(g_path_get_basename(suggestion));
            auto path = choose(true, name);
            if (path.empty()) {
                webkit_download_cancel(d);
                return true;
            }
            auto uri = take(g_filename_to_uri(path.c_str(), nullptr, nullptr));
            webkit_download_set_allow_overwrite(d, true);
            webkit_download_set_destination(d, uri.c_str());
            auto children = gtk_container_get_children(GTK_CONTAINER(downloadRows));
            if (children && GTK_IS_LABEL(children->data))
                gtk_widget_destroy(GTK_WIDGET(children->data));
            g_list_free(children);
            W row = add(downloadRows, box());
            W label = add(row, gtk_label_new(path.c_str()), true);
            gtk_label_set_ellipsize(GTK_LABEL(label), PANGO_ELLIPSIZE_MIDDLE);
            W bar = add(row, gtk_progress_bar_new());
            W cancel = button(row, "Cancel", [d] { webkit_download_cancel(d); });
            g_signal_connect(d, "notify::estimated-progress",
                             G_CALLBACK(+[](WebKitDownload *d, GParamSpec *, W bar) {
                                 gtk_progress_bar_set_fraction(
                                     GTK_PROGRESS_BAR(bar), webkit_download_get_estimated_progress(d));
                             }),
                             bar);
            g_signal_connect(d, "failed", G_CALLBACK(+[](WebKitDownload *, GError *e, W label) {
                                 gtk_label_set_text(GTK_LABEL(label), e->message);
                             }),
                             label);
            g_signal_connect(d, "finished", G_CALLBACK(+[](WebKitDownload *, W cancel) {
                                 gtk_widget_set_sensitive(cancel, false);
                                 gtk_button_set_label(GTK_BUTTON(cancel), "Ended");
                             }),
                             cancel);
            gtk_widget_show_all(downloads);
            return true;
        }),
        nullptr);
}
void privacy() {
    auto manager = webkit_web_context_get_website_data_manager(context);
    webkit_website_data_manager_set_itp_enabled(
        manager, gtk_toggle_button_get_active(GTK_TOGGLE_BUTTON(tracking)));
    WebKitCookieAcceptPolicy options[] = {WEBKIT_COOKIE_POLICY_ACCEPT_NO_THIRD_PARTY,
                                          WEBKIT_COOKIE_POLICY_ACCEPT_NEVER,
                                          WEBKIT_COOKIE_POLICY_ACCEPT_ALWAYS};
    webkit_cookie_manager_set_accept_policy(webkit_web_context_get_cookie_manager(context),
                                            options[indexOf(cookies)]);
}
int main(int argc, char **argv) {
    ephemeral = argc > 1 && string(argv[1]) == "--private";
    init(ephemeral ? "Web • Private" : "Web", "web", 1050, 670);
    notebook();
    context = ephemeral ? webkit_web_context_new_ephemeral() : webkit_web_context_get_default();
    webkit_web_context_set_sandbox_enabled(context, true);
    downloads = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(downloads), "Downloads");
    gtk_window_set_default_size(GTK_WINDOW(downloads), 620, 260);
    gtk_window_set_transient_for(GTK_WINDOW(downloads), GTK_WINDOW(window));
    gtk_container_set_border_width(GTK_CONTAINER(downloads), 16);
    downloadRows = box(true);
    add(downloadRows, styled(gtk_label_new("No downloads yet"), "muted"));
    gtk_container_add(GTK_CONTAINER(downloads), scroll(downloadRows));
    g_signal_connect(downloads, "delete-event", G_CALLBACK(gtk_widget_hide_on_delete), nullptr);
    g_signal_connect(context, "download-started", G_CALLBACK(download), nullptr);
    auto back = [] { webkit_web_view_go_back(view()); };
    auto forward = [] { webkit_web_view_go_forward(view()); };
    auto reload = [] { webkit_web_view_reload(view()); };
    W nav = historyGroup(tools);
    backButton = iconButton(nav, "go-previous-symbolic", "Back", back);
    forwardButton = iconButton(nav, "go-next-symbolic", "Forward", forward);
    reloadButton = iconButton(tools, "view-refresh-symbolic", "Reload", [=] {
        if (webkit_web_view_is_loading(view()))
            webkit_web_view_stop_loading(view());
        else
            reload();
    });
    address = titleField(ephemeral ? "Private search or address" : "Search or enter an address",
                         "edit-find-symbolic", 60);
    auto go = [] {
        auto value = text(address);
        if (value.empty())
            return;
        if (!allowed(value))
            value = value.find_first_of(" \t") == string::npos &&
                            (value.find('.') != string::npos || value.rfind("localhost", 0) == 0)
                        ? "https://" + value
                        : "https://duckduckgo.com/?q=" +
                              take(g_uri_escape_string(value.c_str(), nullptr, false));
        webkit_web_view_load_uri(view(), value.c_str());
        gtk_widget_grab_focus(GTK_WIDGET(view()));
    };
    on(address, "activate", go);
    auto create = [] { newTab(); };
    W actions = cluster(trailing);
    if (!ephemeral)
        star = iconButton(actions, "non-starred-symbolic", "Add bookmark", [] {
            remember("Bookmarks", webkit_web_view_get_uri(view()));
            say("Bookmark saved");
        });
    iconButton(actions, "folder-download-symbolic", "Downloads", [] { gtk_widget_show_all(downloads); });
    iconButton(trailing, "list-add-symbolic", "New tab", create);
    W row = overflow(trailing, "Web menu");
    item(row, "New private window", [] { launch({"tidelight-web", "--private"}); });
    item(row, "Close tab", closeTab);
    if (!ephemeral)
        for (string name : {"Bookmarks", "History"})
            item(row, name, [=] { library(name); });
    divider(row);
    add(row, styled(gtk_label_new("Site privacy"), "section-title"));
    cookies = combo(row, {"Block third-party cookies", "Block all cookies", "Allow cookies"});
    tracking = add(row, gtk_check_button_new_with_label("Block tracking"));
    gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(tracking), true);
    on(cookies, "changed", privacy);
    on(tracking, "toggled", privacy);
    privacy();
    item(row, "Clear website data…", [] {
        if (ask("Clear website data and cookies?", "Clear data", true))
            webkit_website_data_manager_clear(webkit_web_context_get_website_data_manager(context),
                                              WEBKIT_WEBSITE_DATA_ALL, 0, nullptr, nullptr, nullptr);
    });
    bindKey("<Ctrl>n", [] {
        if (ephemeral)
            launch({"tidelight-web", "--private"});
        else
            launch({"tidelight-web"});
    });
    bindKey("<Ctrl>t", create);
    bindKey("<Ctrl>w", closeTab);
    bindKey("<Ctrl>l", [] { gtk_widget_grab_focus(address); });
    bindKey("<Alt>Left", back);
    bindKey("<Alt>Right", forward);
    bindKey("<Ctrl>r", reload);
    bindKey("F5", reload);
    g_signal_connect(tabs, "switch-page", G_CALLBACK(+[](GtkNotebook *, W w, guint, gpointer) {
                         say("");
                         refreshBar(browser(w), true);
                     }),
                     nullptr);
    string url = argc > 1 && !ephemeral ? argv[1] : "about:blank";
    if (g_path_is_absolute(url.c_str()))
        url = take(g_filename_to_uri(url.c_str(), nullptr, nullptr));
    newTab(url);
    command("File", "New tab", create, "<Ctrl>t");
    command("File", "New private window", [] { launch({"tidelight-web", "--private"}); });
    command("File", "Close tab", closeTab, "<Ctrl>w");
    command("View", "Back", back, "<Alt>Left");
    command("View", "Forward", forward, "<Alt>Right");
    command("View", "Reload", reload, "<Ctrl>r");
    command("View", "Downloads", [] { gtk_widget_show_all(downloads); });
    if (!ephemeral)
        for (string name : {"Bookmarks", "History"})
            command("View", name, [=] { library(name); });
    return run();
}
