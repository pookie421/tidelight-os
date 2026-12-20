#include "ui.hpp"
#include <gtksourceview/gtksource.h>
#include <fstream>
#include <sys/file.h>
#include <unistd.h>
#include <filesystem>
namespace fs = std::filesystem;
const vector<string> encodings = {"UTF-8", "ISO-8859-1", "WINDOWS-1252", "UTF-16LE", "UTF-16BE"};
constexpr size_t limit = 16 * 1024 * 1024, chunk = 512 * 1024;
struct Document {
    W view, page, encoding;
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
        gtk_notebook_set_tab_label_text(GTK_NOTEBOOK(tabs), page, label.c_str());
    }
    void highlight() {
        auto lang = path.empty() || size > 1024 * 1024
                        ? nullptr
                        : gtk_source_language_manager_guess_language(
                              gtk_source_language_manager_get_default(), path.c_str(), nullptr);
        gtk_source_buffer_set_language(GTK_SOURCE_BUFFER(buffer), lang);
    }
    void load() {
        if (path.empty())
            return;
        loaded = false;
        GFile *file = g_file_new_for_path(path.c_str());
        GError *err = nullptr;
        auto info = g_file_query_info(file, "standard::size,standard::type,etag::value",
                                      G_FILE_QUERY_INFO_NONE, nullptr, &err);
        g_object_unref(file);
        if (failed(err))
            return;
        size = g_file_info_get_size(info);
        auto tag = g_file_info_get_etag(info);
        etag = tag ? tag : "";
        bool regular = g_file_info_get_file_type(info) == G_FILE_TYPE_REGULAR;
        g_object_unref(info);
        if (!regular) {
            say("Open a regular text file");
            return;
        }
        large = size > limit;
        gtk_text_view_set_editable(GTK_TEXT_VIEW(view), !large);
        std::ifstream in(path, std::ios::binary);
        in.seekg(offset);
        string raw(std::min(size, large ? chunk : limit), '\0');
        in.read(raw.data(), raw.size());
        if (in.bad() || (!in.eof() && in.fail())) {
            say("Read failed");
            return;
        }
        raw.resize(in.gcount());
        auto enc = encodings[indexOf(encoding)];
        string data;
        if (large && enc == "UTF-8")
            data = take(g_utf8_make_valid(raw.data(), raw.size()));
        else {
            gsize written = 0, read = 0;
            auto p = g_convert(raw.data(), raw.size(), "UTF-8", enc.c_str(), &read, &written, &err);
            if (failed(err)) {
                say("Cannot decode file. Select an encoding and Reload.");
                return;
            }
            data.assign(p, written);
            g_free(p);
            if (read != raw.size() || data.find('\0') != string::npos) {
                say("Binary or incomplete text. Check encoding.");
                return;
            }
        }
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
    W row = add(d->page, box());
    d->encoding = combo(row, encodings);
    button(row, "Reload", [d] {
        if (!gtk_text_buffer_get_modified(d->buffer) || ask("Discard current changes and reload?"))
            d->load();
    });
    for (int step : {-1, 1})
        button(row, step < 0 ? "Previous block" : "Next block", [=] {
            if (!d->large)
                return;
            if (step < 0 && d->offset >= chunk)
                d->offset -= chunk;
            if (step > 0 && d->offset + chunk < d->size)
                d->offset += chunk;
            d->load();
        });
    d->view = gtk_source_view_new();
    d->buffer = gtk_text_view_get_buffer(GTK_TEXT_VIEW(d->view));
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
    button(tools, "New", create);
    button(tools, "Open", open);
    button(tools, "Save", save);
    button(tools, "Save as", [] { doc()->save(true); });
    button(tools, "Close", close);
    button(tools, "Undo", [] {
        auto b = GTK_SOURCE_BUFFER(doc()->buffer);
        if (!doc()->large && gtk_source_buffer_can_undo(b))
            gtk_source_buffer_undo(b);
    });
    button(tools, "Redo", [] {
        auto b = GTK_SOURCE_BUFFER(doc()->buffer);
        if (!doc()->large && gtk_source_buffer_can_redo(b))
            gtk_source_buffer_redo(b);
    });
    bindKey("<Ctrl><Shift>s", [] { doc()->save(true); });
    bindKey("<Ctrl>n", create);
    bindKey("<Ctrl>o", open);
    bindKey("<Ctrl>s", save);
    bindKey("<Ctrl>w", close);
    W row = add(body, box()), query = entry(row, "Find"), replacement = entry(row, "Replace with");
    auto find = [=](bool replace, bool all) {
        auto d = doc();
        auto b = d->buffer;
        auto needle = text(query), value = text(replacement);
        if (needle.empty() || (replace && d->large))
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
    bindKey("<Ctrl>f", [=] { gtk_widget_grab_focus(query); });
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
    return run();
}
