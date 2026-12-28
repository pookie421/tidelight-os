// Build one test per application. Run the actual entry point in a disposable
// working directory and drive its widgets from the GTK main loop.
#include <cassert>
#include <cstdio>
#include <fstream>
#include <filesystem>
#include <chrono>
#include <cairo-pdf.h>
#define main appMain
#if defined(TEST_files)
#include "../apps/files.cpp"
#elif defined(TEST_web)
#include "../apps/web.cpp"
#elif defined(TEST_editor)
#include "../apps/editor.cpp"
#elif defined(TEST_preview)
#include "../apps/preview.cpp"
#elif defined(TEST_terminal)
#include "../apps/terminal.cpp"
#elif defined(TEST_screenshot)
#include "../apps/screenshot.cpp"
#elif defined(TEST_calculator)
#include "../apps/calculator.cpp"
#endif
#undef main
namespace test {
namespace fs = std::filesystem;
W lookup(W w, GType type, string label = "") {
    if (g_type_is_a(G_OBJECT_TYPE(w), type) &&
        (label.empty() ||
         (GTK_IS_BUTTON(w) && atk_object_get_name(gtk_widget_get_accessible(w)) &&
          label == atk_object_get_name(gtk_widget_get_accessible(w))) ||
         (GTK_IS_BUTTON(w) && gtk_button_get_label(GTK_BUTTON(w)) &&
          label == gtk_button_get_label(GTK_BUTTON(w)))))
        return w;
    if (!GTK_IS_CONTAINER(w))
        return nullptr;
    auto children = gtk_container_get_children(GTK_CONTAINER(w));
    W result = nullptr;
    for (auto node = children; node && !result; node = node->next)
        result = lookup(GTK_WIDGET(node->data), type, label);
    g_list_free(children);
    return result;
}
void click(string name) {
    auto w = lookup(window, GTK_TYPE_BUTTON, name);
    if (!w)
        w = lookup(header, GTK_TYPE_BUTTON, name);
    assert(w);
    gtk_button_clicked(GTK_BUTTON(w));
}
#if defined(TEST_files) || defined(TEST_web)
void verifyHistoryGroup() {
    auto group = gtk_widget_get_parent(backButton);
    assert(group == gtk_widget_get_parent(forwardButton));
    assert(gtk_style_context_has_class(gtk_widget_get_style_context(group), "history-group"));
    assert(gtk_box_get_spacing(GTK_BOX(group)) == 0);
    char *name = nullptr;
    g_object_get(gtk_settings_get_default(), "gtk-theme-name", &name, nullptr);
    auto theme = take(name);
    if (!gtk_widget_get_mapped(group) || (theme != "Tidelight" && theme != "Tidelight-Light"))
        return;
    for (auto button : {backButton, forwardButton}) {
        assert(gtk_widget_get_allocated_width(button) == 32);
        assert(gtk_widget_get_allocated_height(button) == 32);
    }
}
#endif
gboolean verify(gpointer) {
#if defined(TEST_files)
    static int stage = 0;
    auto b = active();
    auto model = b->filtered;
    static Paths selected;
    if (stage == 0) {
        if (b->busy || gtk_tree_model_iter_n_children(model, nullptr) != 1502)
            return true;
        verifyHistoryGroup();
        assert(!gtk_notebook_get_show_tabs(GTK_NOTEBOOK(tabs)));
        assert(!gtk_widget_get_visible(b->fields));
        click("Filter files");
        assert(gtk_widget_get_visible(b->query) && !gtk_widget_get_visible(b->loc));
        GtkTreeIter iter;
        assert(gtk_tree_model_get_iter_first(model, &iter));
        assert(b->value(iter, Name) == "Nested");
        for (string q : {"000", "ment", "STRASSE"}) {
            auto t = g_get_monotonic_time();
            set(b->query, q);
            int n = gtk_tree_model_iter_n_children(model, nullptr);
            printf("Filter %s • %d rows • %.2f ms\n", q.c_str(), n,
                   (g_get_monotonic_time() - t) / 1000.);
            assert(n == (q == "000" ? 101 : q == "ment" ? 1500 : 1));
        }
        set(b->query, "unmatched");
        assert(gtk_widget_get_visible(b->placeholder));
        assert(string(gtk_label_get_text(GTK_LABEL(b->heading))) == "No matching files");
        gtk_button_clicked(GTK_BUTTON(b->recovery));
        assert(b->needle.empty() && !gtk_widget_get_visible(b->fields));
        assert(!gtk_widget_get_visible(b->placeholder));
        b->sort(Bytes);
        b->sort(Bytes);
        auto size = gtk_tree_view_get_column(GTK_TREE_VIEW(b->tree), 1);
        assert(gtk_tree_view_column_get_sort_indicator(size));
        assert(gtk_tree_view_column_get_sort_order(size) == GTK_SORT_DESCENDING);
        click("Filter files");
        set(b->query, "Nested");
        gtk_tree_selection_select_all(gtk_tree_view_get_selection(GTK_TREE_VIEW(b->tree)));
        selected = b->selected();
        assert(selected.size() == 1);
        b->resize(532);
        assert(!gtk_widget_get_visible(b->sidebar) && gtk_widget_get_visible(placesButton));
        click("Places (F9)");
        assert(gtk_widget_get_visible(b->sidebar) && !gtk_widget_get_visible(b->canvas));
        assert(!gtk_widget_get_visible(b->placesTitle));
        click("Files (F9)");
        b->resize(350);
        assert(!gtk_tree_view_column_get_visible(size));
        assert(string(gtk_label_get_text(GTK_LABEL(status))).find("Largest first") != string::npos);
        b->resize(760);
        assert(gtk_widget_get_visible(b->sidebar) && gtk_widget_get_visible(b->canvas));
        assert(gtk_widget_get_visible(b->placesTitle) && gtk_tree_view_column_get_visible(size));
        assert(b->needle == "nested" && b->selected() == selected);
        assert(string(gtk_label_get_text(GTK_LABEL(status))) == "1 of 1 match selected");
        b->visit(b->uri, false);
        ++stage;
        return true;
    }
    if (stage == 1) {
        if (b->busy)
            return true;
        assert(b->selected() == selected && b->needle == "nested");
        std::ofstream("source/added") << "test";
        ++stage;
        return true;
    }
    if (stage == 2 || stage == 3) {
        assert(b->selected() == selected);
        if (b->busy || b->rows.size() != (stage == 2 ? 1504 : 1503))
            return true;
        if (stage == 2) {
            fs::remove("source/added");
            ++stage;
            return true;
        }
        b->copy(false);
        tab(fs::absolute("target").string());
        assert(gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 2);
        assert(gtk_notebook_get_show_tabs(GTK_NOTEBOOK(tabs)));
        active()->paste();
        stage++;
        return true;
    }
    if (!fs::exists("target/Nested/sub/item"))
        return true;
    assert(readState("target/Nested/sub/item") == "recursive");
    if (b->busy)
        return true;
    if (stage == 4) {
        b->visit(fs::absolute("missing").string());
        ++stage;
        return true;
    }
    if (stage == 5) {
        assert(!b->error.empty() && gtk_widget_get_visible(b->placeholder));
        fs::create_directory("missing");
        gtk_button_clicked(GTK_BUTTON(b->recovery));
        ++stage;
        return true;
    }
    assert(b->error.empty() && gtk_widget_get_visible(b->placeholder));
    assert(string(gtk_label_get_text(GTK_LABEL(b->heading))) == "This folder is empty");
    closeTab();
    assert(active()->selected() == selected && active()->needle == "nested");
#elif defined(TEST_editor)
    auto d = doc();
    if (d->loading)
        return true;
    if (d->path == "test.cpp") {
        assert(d->contents() == "One wave");
        assert(gtk_source_buffer_get_language(GTK_SOURCE_BUFFER(d->buffer)));
        click("Find and replace");
        auto q = lookup(body, GTK_TYPE_ENTRY);
        set(q, "wave");
        click("Find next");
        assert(gtk_text_buffer_get_has_selection(d->buffer));
        click("Replace");
        assert(d->contents() == "One ");
        assert(d->save(false));
        assert(readState("test.cpp") == "One ");
        gtk_text_buffer_insert_at_cursor(d->buffer, "unsaved", -1);
        std::ofstream("test.cpp") << "external";
        assert(!d->save(false));
        assert(readState("test.cpp") == "external");
        openDoc("large.txt");
        return true;
    }
    assert(doc()->large && !gtk_text_view_get_editable(GTK_TEXT_VIEW(doc()->view)));
    assert(doc()->contents().size() == chunk);
    assert(gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 2);
#elif defined(TEST_web)
    auto title = webkit_web_view_get_title(view());
    if (!title || string(title) != "Compatible")
        return true;
    verifyHistoryGroup();
    assert(webkit_web_context_get_sandbox_enabled(context));
    assert(webkit_web_context_is_ephemeral(context) == ephemeral);
    assert(text(address).find("test.html") != string::npos);
    if (!ephemeral) {
        click("Add bookmark");
        assert(readState(state("Bookmarks")).find("test.html") != string::npos);
        assert(!readState(state("History")).empty());
    }
    newTab();
    assert(gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 2);
#elif defined(TEST_preview)
    static bool opened = false;
    if (!opened && !pdf)
        return true;
    if (!opened) {
        assert(pdf && count == 2);
        set(query, "needle");
        find();
        assert(page == 1 && !hits.empty());
        auto surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, 120, 120);
        auto cr = cairo_create(surface);
        paint(cr, page, 120, 120, true);
        assert(cairo_status(cr) == CAIRO_STATUS_SUCCESS);
        cairo_destroy(cr);
        cairo_surface_write_to_png(surface, "image.png");
        cairo_surface_destroy(surface);
        opened = true;
        load("image.png");
        return true;
    }
    if (!image)
        return true;
    assert(cache.empty());
    assert(image && gdk_pixbuf_get_width(image) == 120);
    click("Rotate");
#elif defined(TEST_terminal)
    if (!g_object_get_data(G_OBJECT(term()), "exited"))
        return true;
    assert(string(gtk_label_get_text(GTK_LABEL(status))).find("status 0") != string::npos);
    char cmd[] = "/usr/bin/true";
    char *args[] = {cmd, nullptr};
    session(args);
    assert(gtk_notebook_get_n_pages(GTK_NOTEBOOK(tabs)) == 2);
#elif defined(TEST_screenshot)
    assert(shot && gdk_pixbuf_get_width(shot) > 10);
    gtk_combo_box_set_active(GTK_COMBO_BOX(mode), 0);
    x0 = startY = 0;
    x1 = endY = 10;
    apply();
    assert(gdk_pixbuf_get_width(shot) == 10);
    gtk_combo_box_set_active(GTK_COMBO_BOX(mode), 1);
    apply();
    assert(gdk_pixbuf_save(shot, "capture.png", "png", nullptr, nullptr));
#elif defined(TEST_calculator)
    for (string s : {"2", "+", "3", "×", "4", "="})
        click(s);
    auto input = lookup(window, GTK_TYPE_ENTRY);
    assert(text(input) == "14");
    click("÷");
    click("2");
    click("=");
    assert(text(input) == "7");
#endif
    assert(g_menu_model_get_n_items(G_MENU_MODEL(commands)) > 0);
    puts("PASS");
    gtk_main_quit();
    return false;
}
} // namespace test
int main(int argc, char **argv) {
    using namespace test;
    assert(argc >= 1);
    g_timeout_add(150, verify, nullptr);
#if defined(TEST_files)
    fs::create_directories("source/Nested/sub");
    fs::create_directories("target");
    std::ofstream("source/Nested/sub/item") << "recursive";
    std::ofstream("source/.hidden") << "hidden";
    std::ofstream("source/Straße") << "test";
    for (int i = 1499; i >= 0; --i) {
        char name[64];
        snprintf(name, sizeof(name), "source/Document %05d.txt", i);
        std::ofstream(name) << "file";
    }
    char path[] = "source";
    char *args[] = {argv[0], path, nullptr};
    return appMain(2, args);
#elif defined(TEST_editor)
    std::ofstream("test.cpp") << "One wave";
    std::ofstream("large.txt") << string(17 * 1024 * 1024, 'a');
    char path[] = "test.cpp";
    char *args[] = {argv[0], path, nullptr};
    return appMain(2, args);
#elif defined(TEST_preview)
    auto pdfSurface = cairo_pdf_surface_create("test.pdf", 200, 300);
    auto ctx = cairo_create(pdfSurface);
    cairo_show_page(ctx);
    cairo_move_to(ctx, 30, 60);
    cairo_show_text(ctx, "needle");
    cairo_show_page(ctx);
    cairo_destroy(ctx);
    cairo_surface_destroy(pdfSurface);
    char path[] = "test.pdf";
    char *args[] = {argv[0], path, nullptr};
    return appMain(2, args);
#elif defined(TEST_terminal)
    char opt[] = "-x", cmd[] = "/usr/bin/true";
    char *args[] = {argv[0], opt, cmd, nullptr};
    return appMain(3, args);
#elif defined(TEST_web)
    std::ofstream("test.html")
        << R"(<style>main{display:grid}</style><main>Example</main><script type="module">
 const el=document.querySelector("main");
 const r=await fetch("data:text/plain,ok");
 if(await r.text()==="ok" && getComputedStyle(el).display==="grid" && WebAssembly.validate(new Uint8Array([0,97,115,109,1,0,0,0])))document.title="Compatible";
 </script>)";
    auto path = fs::absolute("test.html").string();
    char *args[] = {argv[0], path.data(), nullptr};
    return appMain(2, args);
#elif defined(TEST_calculator)
    (void)argv;
    return appMain();
#else
    return appMain(argc, argv);
#endif
}
