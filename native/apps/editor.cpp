#include "worker.hpp"
#include <gtksourceview/gtksource.h>
#include <fstream>
#include <sys/file.h>
#include <unistd.h>
#include <filesystem>
namespace fs = std::filesystem;
const vector<string> encodings = {"UTF-8", "ISO-8859-1", "WINDOWS-1252", "UTF-16LE", "UTF-16BE"};
constexpr size_t limit = 16 * 1024 * 1024, chunk = 512 * 1024;
struct Document {
    W view, page, encoding, options, blocks;
    GtkTextBuffer *buffer;
    string path, etag, draft;
    size_t offset = 0, size = 0;
    bool dirty = false, large = false, loaded = false;
    int lock = -1;
    bool claim() {
        lock = ::open((draft + ".lock").c_str(), O_CREAT | O_RDWR | O_CLOEXEC, 0600);
        if (lock < 0)
            return false;
        if (flock(lock, LOCK_EX | LOCK_NB) == 0)
            return true;
        ::close(lock);
        lock = -1;
        return false;
    }
    ~Document() {
        if (lock >= 0) {
            std::remove((draft + ".lock").c_str());
            ::close(lock);
        }
    }
    string contents() {
        GtkTextIter a, b;
        gtk_text_buffer_get_bounds(buffer, &a, &b);
        return take(gtk_text_buffer_get_text(buffer, &a, &b, true));
    }
    void title() {
        string label = path.empty() ? "Untitled" : take(g_path_get_basename(path.c_str()));
        if (large)
            label += " (read only • " + std::to_string(offset / 1024) + " KiB)";
        if (gtk_text_buffer_get_modified(buffer))
            label = "• " + label;
        tabTitle(page, label);
        if (page == current())
            gtk_header_bar_set_title(GTK_HEADER_BAR(header), label.c_str());
    }
    void highlight() {
        auto lang = path.empty() || size > 1024 * 1024
                        ? nullptr
                        : gtk_source_language_manager_guess_language(
                              gtk_source_language_manager_get_default(), path.c_str(), nullptr);
        gtk_source_buffer_set_language(GTK_SOURCE_BUFFER(buffer), lang);
    }
    Worker reader;
    bool loading = false;
    struct Read {
        string path, enc;
        size_t offset;
        string error, data, etag;
        size_t size = 0;
        bool large = false;
        Read(string path, string enc, size_t offset) : path(path), enc(enc), offset(offset) {}
        void run(GCancellable *token) {
            GFile *file = g_file_new_for_path(path.c_str());
            GError *err = nullptr;
            auto info = g_file_query_info(file, "standard::size,standard::type,etag::value",
                                          G_FILE_QUERY_INFO_NONE, token, &err);
            g_object_unref(file);
            if (err) {
                error = err->message;
                g_error_free(err);
                return;
            }
            size = g_file_info_get_size(info);
            auto tag = g_file_info_get_etag(info);
            etag = tag ? tag : "";
            bool regular = g_file_info_get_file_type(info) == G_FILE_TYPE_REGULAR;
            g_object_unref(info);
            if (!regular) {
                error = "Open a regular text file";
                return;
            }
            large = size > limit;
            if (g_cancellable_is_cancelled(token))
                return;
            std::ifstream in(path, std::ios::binary);
            in.seekg(offset);
            string raw(std::min(size, large ? chunk : limit), '\0');
            in.read(raw.data(), raw.size());
            if (in.bad() || (!in.eof() && in.fail())) {
                error = "Read failed";
                return;
            }
            raw.resize(in.gcount());
            if (g_cancellable_is_cancelled(token))
                return;
            if (large && enc == "UTF-8")
                data = take(g_utf8_make_valid(raw.data(), raw.size()));
            else {
                gsize written = 0, read = 0;
                auto p = g_convert(raw.data(), raw.size(), "UTF-8", enc.c_str(), &read, &written, &err);
                if (err) {
                    g_error_free(err);
                    error = "Cannot decode file. Select an encoding and Reload.";
                    return;
                }
                data.assign(p, written);
                g_free(p);
                if (read != raw.size() || data.find('\0') != string::npos) {
                    error = "Binary or incomplete text. Check encoding.";
                    return;
                }
            }
        }
    };
    void load() {
        if (path.empty())
            return;
        loading = true;
        gtk_text_view_set_editable(GTK_TEXT_VIEW(view), false);
        auto result = std::make_shared<Read>(path, encodings[indexOf(encoding)], offset);
        reader.start([result](GCancellable *token) { result->run(token); }, [this, result] {
            loading = false;
            if (!result->error.empty()) {
                gtk_text_view_set_editable(GTK_TEXT_VIEW(view), !large);
                say(result->error);
                return;
            }
            size = result->size;
            etag = result->etag;
            large = result->large;
            gtk_text_view_set_editable(GTK_TEXT_VIEW(view), !large);
            if (large)
                reveal(options, true);
            apply(result->data);
        });
    }
    void apply(const string &data) {
        gtk_source_buffer_begin_not_undoable_action(GTK_SOURCE_BUFFER(buffer));
        gtk_text_buffer_set_text(buffer, data.data(), data.size());
        gtk_source_buffer_end_not_undoable_action(GTK_SOURCE_BUFFER(buffer));
        gtk_text_buffer_set_modified(buffer, false);
        dirty = false;
        loaded = true;
        std::remove(draft.c_str());
        highlight();
        title();
        say(large ? "Large file • browse read-only blocks with Previous and Next" : "");
    }
    bool save(bool as) {
        if (loading)
            return false;
        if (large) {
            say("Large file is read only");
            return false;
        }
        auto dest = as || path.empty() || !loaded ? choose(true) : path;
        if (dest.empty())
            return false;
        auto input = contents();
        gsize n = 0;
        GError *e = nullptr;
        auto p = g_convert(input.data(), input.size(), encodings[indexOf(encoding)].c_str(), "UTF-8",
                           nullptr, &n, &e);
        if (failed(e))
            return false;
        auto f = g_file_new_for_path(dest.c_str());
        char *tag = nullptr;
        bool ok =
            g_file_replace_contents(f, p, n, dest == path && !etag.empty() ? etag.c_str() : nullptr,
                                    false, G_FILE_CREATE_NONE, &tag, nullptr, &e);
        g_free(p);
        g_object_unref(f);
        if (!ok) {
            failed(e);
            return false;
        }
        loaded = true;
        path = dest;
        etag = take(tag);
        size = n;
        gtk_text_buffer_set_modified(buffer, false);
        dirty = false;
        std::remove(draft.c_str());
        highlight();
        title();
        say("Saved " + path);
        return true;
    }
    bool canClose() {
        if (!gtk_text_buffer_get_modified(buffer))
            return true;
        gtk_notebook_set_current_page(GTK_NOTEBOOK(tabs),
                                      gtk_notebook_page_num(GTK_NOTEBOOK(tabs), page));
        W d = gtk_message_dialog_new(GTK_WINDOW(window), GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION,
                                     GTK_BUTTONS_CANCEL, "Save changes to %s?",
                                     path.empty() ? "Untitled" : path.c_str());
        gtk_dialog_add_buttons(GTK_DIALOG(d), "Discard", GTK_RESPONSE_REJECT, "Save",
                               GTK_RESPONSE_ACCEPT, nullptr);
        int r = gtk_dialog_run(GTK_DIALOG(d));
        gtk_widget_destroy(d);
        return r == GTK_RESPONSE_REJECT || (r == GTK_RESPONSE_ACCEPT && save(false));
    }
};
Document *doc(W p = nullptr) {
    return static_cast<Document *>(g_object_get_data(G_OBJECT(p ? p : current()), "document"));
}
void openDoc(string path = "", string recovery = "") {
    auto d = new Document{};
    d->path = path;
    d->draft = recovery.empty() ? state("draft-" + take(g_uuid_string_random())) : recovery;
    if (!d->claim() && !recovery.empty()) {
        delete d;
        return;
    }
    d->page = box(true);
    g_object_set_data_full(
        G_OBJECT(d->page), "document", d, +[](gpointer p) { delete static_cast<Document *>(p); });
    g_signal_connect(d->page, "destroy", G_CALLBACK(+[](W, Document *d) { d->reader.cancel(); }), d);
    W row = d->options = add(d->page, styled(box(), "utility-strip"));
    gtk_widget_set_no_show_all(row, true);
    add(row, gtk_label_new("Encoding"));
    d->encoding = combo(row, encodings);
    button(row, "Reload", [d] {
        if (!gtk_text_buffer_get_modified(d->buffer) || ask("Discard current changes and reload?", "Discard changes", true))
            d->load();
    });
    d->blocks = add(row, box());
    for (int step : {-1, 1})
        button(d->blocks, step < 0 ? "Previous block" : "Next block", [=] {
            if (!d->large)
                return;
            if (step < 0 && d->offset >= chunk)
                d->offset -= chunk;
            if (step > 0 && d->offset + chunk < d->size)
                d->offset += chunk;
            d->load();
        });
    iconButton(row, "window-close-symbolic", "Hide document options",
               [d] { reveal(d->options, false); });
    d->view = gtk_source_view_new();
    gtk_text_view_set_top_margin(GTK_TEXT_VIEW(d->view), 16);
    gtk_text_view_set_left_margin(GTK_TEXT_VIEW(d->view), 12);
    gtk_text_view_set_right_margin(GTK_TEXT_VIEW(d->view), 12);
    gtk_text_view_set_bottom_margin(GTK_TEXT_VIEW(d->view), 16);
    gtk_text_view_set_pixels_below_lines(GTK_TEXT_VIEW(d->view), 3);
    d->buffer = gtk_text_view_get_buffer(GTK_TEXT_VIEW(d->view));
    auto scheme = +[](GtkSettings *settings, GParamSpec *, GtkSourceBuffer *buf) {
        char *name = nullptr;
        g_object_get(settings, "gtk-theme-name", &name, nullptr);
        auto theme = take(name);
        auto manager = gtk_source_style_scheme_manager_get_default();
        gtk_source_buffer_set_style_scheme(buf,
                                           gtk_source_style_scheme_manager_get_scheme(
                                               manager, theme == "Tidelight" ? "tidelight-dark" : "classic"));
    };
    scheme(gtk_settings_get_default(), nullptr, GTK_SOURCE_BUFFER(d->buffer));
    g_signal_connect_object(gtk_settings_get_default(), "notify::gtk-theme-name", G_CALLBACK(scheme),
                            d->buffer, G_CONNECT_DEFAULT);
    gtk_text_view_set_monospace(GTK_TEXT_VIEW(d->view), true);
    gtk_source_view_set_show_line_numbers(GTK_SOURCE_VIEW(d->view), true);
    add(d->page, scroll(d->view), true);
    append(d->page, "Untitled");
    g_signal_connect(d->buffer, "changed",
                     G_CALLBACK(+[](GtkTextBuffer *, Document *d) { d->dirty = true; }), d);
    g_signal_connect(d->buffer, "modified-changed",
                     G_CALLBACK(+[](GtkTextBuffer *, Document *d) { d->title(); }), d);
    if (!recovery.empty()) {
        gtk_text_buffer_set_text(d->buffer, readState(recovery).c_str(), -1);
        gtk_text_buffer_set_modified(d->buffer, true);
        say("Recovered draft • Save as a new file");
    } else
        d->load();
    d->title();

    gtk_widget_grab_focus(d->view);
}
int main(int argc, char **argv) {
    init("Text Editor", "notes");
    notebook();
    auto create = [] { openDoc(); };
    auto open = [] {
        auto p = choose();
        if (!p.empty())
            openDoc(p);
    };
    auto save = [] { doc()->save(false); };
    auto close = [] {
        if (gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 1) {
            closeTab();
            return;
        }
        if (doc()->canClose()) {
            std::remove(doc()->draft.c_str());
            closeTab();
        }
    };
    closePage = close;
    auto group = cluster(tools);
    iconButton(group, "document-new-symbolic", "New document", create);
    iconButton(group, "document-open-symbolic", "Open", open);
    auto edits = cluster(tools);
    iconButton(edits, "edit-undo-symbolic", "Undo", [] {
        auto b = GTK_SOURCE_BUFFER(doc()->buffer);
        if (!doc()->loading && !doc()->large && gtk_source_buffer_can_undo(b))
            gtk_source_buffer_undo(b);
    });
    iconButton(edits, "edit-redo-symbolic", "Redo", [] {
        auto b = GTK_SOURCE_BUFFER(doc()->buffer);
        if (!doc()->loading && !doc()->large && gtk_source_buffer_can_redo(b))
            gtk_source_buffer_redo(b);
    });
    bindKey("<Ctrl><Shift>s", [] { doc()->save(true); });
    bindKey("<Ctrl>n", create);
    bindKey("<Ctrl>o", open);
    bindKey("<Ctrl>s", save);
    bindKey("<Ctrl>w", close);
    W row = panel(), query = entry(row, "Find"), replacement = entry(row, "Replace with");
    auto find = [=](bool replace, bool all) {
        auto d = doc();
        auto b = d->buffer;
        auto needle = text(query), value = text(replacement);
        if (needle.empty() || (replace && (d->large || d->loading)))
            return;
        GtkTextIter pos, a, z;
        gtk_text_buffer_get_iter_at_mark(b, &pos, gtk_text_buffer_get_insert(b));
        if (all)
            gtk_text_buffer_get_start_iter(b, &pos);
        else if (replace && gtk_text_buffer_get_selection_bounds(b, &a, &z))
            pos = a;
        auto next = [&] {
            return gtk_text_iter_forward_search(&pos, needle.c_str(), GTK_TEXT_SEARCH_CASE_INSENSITIVE,
                                                &a, &z, nullptr);
        };
        bool found = next();
        if (!found && !all) {
            gtk_text_buffer_get_start_iter(b, &pos);
            found = next();
        }
        if (!found) {
            say("No match");
            return;
        }
        if (!replace) {
            gtk_text_buffer_select_range(b, &z, &a);
        } else {
            gtk_text_buffer_begin_user_action(b);
            do {
                gtk_text_buffer_delete(b, &a, &z);
                gtk_text_buffer_insert(b, &a, value.data(), value.size());
                pos = a;
            } while (all && next());
            gtk_text_buffer_end_user_action(b);
            gtk_text_buffer_place_cursor(b, &pos);
        }
        gtk_text_view_scroll_mark_onscreen(GTK_TEXT_VIEW(d->view), gtk_text_buffer_get_insert(b));
    };
    auto next = [=] { find(false, false); };
    on(query, "activate", next);
    bindKey("F3", next);
    button(row, "Find next", next);
    button(row, "Replace", [=] { find(true, false); });
    button(row, "Replace all", [=] { find(true, true); });
    auto search = [=] {
        reveal(row, true);
        gtk_widget_grab_focus(query);
    };
    bindKey("<Ctrl>f", search);
    iconButton(row, "window-close-symbolic", "Dismiss search", [=] {
        reveal(row, false);
        gtk_widget_grab_focus(doc()->view);
    });
    iconButton(trailing, "edit-find-symbolic", "Find and replace", search);
    styled(button(trailing, "Save", save), "suggested-action");
    W more = overflow(trailing, "Document menu");
    item(more, "Save as…", [] { doc()->save(true); });
    item(more, "Encoding and reload…", [] {
        auto d = doc();
        reveal(d->options, true);
        gtk_widget_set_visible(d->blocks, d->large);
    });
    item(more, "Close document", close);
    g_signal_connect_after(
        tabs, "switch-page",
        G_CALLBACK(+[](GtkNotebook *, W page, guint, gpointer) { doc(page)->title(); }), nullptr);
    std::error_code ec;
    for (auto &p : fs::directory_iterator(state(""), ec))
        if (p.path().filename().string().rfind("draft-", 0) == 0 && p.path().extension().empty() &&
            p.is_regular_file(ec) && p.file_size(ec) <= limit * 4)
            openDoc("", p.path());
    for (int i = 1; i < argc; i++)
        openDoc(argv[i]);
    if (!current())
        openDoc();
    g_timeout_add_seconds(
        5,
        +[](gpointer) -> gboolean {
            for (int i = 0; W page = gtk_notebook_get_nth_page(GTK_NOTEBOOK(tabs), i); ++i) {
                auto d = doc(page);
                if (d->lock >= 0 && d->dirty && gtk_text_buffer_get_modified(d->buffer) &&
                    store(d->draft, d->contents()))
                    d->dirty = false;
            }
            return true;
        },
        nullptr);
    g_signal_connect(window, "delete-event", G_CALLBACK(+[](W, GdkEvent *, gpointer) -> gboolean {
                         auto n = GTK_NOTEBOOK(tabs);
                         for (int i = 0; i < gtk_notebook_get_n_pages(n); i++)
                             if (!doc(gtk_notebook_get_nth_page(n, i))->canClose())
                                 return true;
                         for (int i = 0; i < gtk_notebook_get_n_pages(n); i++)
                             std::remove(doc(gtk_notebook_get_nth_page(n, i))->draft.c_str());
                         return false;
                     }),
                     nullptr);
    command("File", "New document", create, "<Ctrl>n");
    command("File", "Open…", open, "<Ctrl>o");
    command("File", "Save", save, "<Ctrl>s");
    command("File", "Save as…", [] { doc()->save(true); }, "<Ctrl><Shift>s");
    command("File", "Close document", close, "<Ctrl>w");
    command("Edit", "Find and replace", search, "<Ctrl>f");
    command("Edit", "Find next", next, "F3");
    return run();
}
