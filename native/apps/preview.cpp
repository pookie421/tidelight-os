#include "worker.hpp"
#include <list>
#include <poppler.h>
PopplerDocument *pdf = nullptr;
GdkPixbuf *image = nullptr;
W canvas, viewport, strip, query, side, empty, previousButton, nextButton, rotateButton;
int page = 0, count = 0, group = -1;
double zoom = 0;
string previous;
int lastHit = -1;
vector<PopplerRectangle> hits;
// Keep thumbnails and recent pages under a shared 32 MiB budget. Highlights
// and print output remain independent of the cached screen raster.
struct Raster {
    int page, width, height;
    std::shared_ptr<cairo_surface_t> surface;
};
std::list<Raster> cache;
void renderPage(cairo_t *cr, PopplerPage *p, int number, double w, double h, double scale) {
    double dx, dy;
    cairo_surface_get_device_scale(cairo_get_target(cr), &dx, &dy);
    double pixels = scale * std::max(dx, dy);
    int width = std::ceil(w * pixels), height = std::ceil(h * pixels);
    constexpr long budget = 8 * 1024 * 1024;
    if (width <= 0 || height <= 0 || long(width) * height > budget) {
        poppler_page_render(p, cr);
        return;
    }
    auto match = std::find_if(cache.begin(), cache.end(), [=](const Raster &r) {
        return r.page == number && r.width == width && r.height == height;
    });
    if (match == cache.end()) {
        long used = long(width) * height;
        for (auto &r : cache)
            used += long(r.width) * r.height;
        while (used > budget || cache.size() >= 14) {
            used -= long(cache.back().width) * cache.back().height;
            cache.pop_back();
        }
        auto surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, width, height);
        auto target = cairo_create(surface);
        cairo_set_source_rgb(target, 1, 1, 1);
        cairo_paint(target);
        cairo_scale(target, width / w, height / h);
        poppler_page_render(p, target);
        cairo_destroy(target);
        cache.push_front({number, width, height, {surface, cairo_surface_destroy}});
    } else
        cache.splice(cache.begin(), cache, match);
    cairo_save(cr);
    cairo_scale(cr, w / width, h / height);
    cairo_set_source_surface(cr, cache.front().surface.get(), 0, 0);
    cairo_paint(cr);
    cairo_restore(cr);
}
void paint(cairo_t *cr, int number, double width, double height, bool print = false) {
    if (!pdf && !image)
        return;
    double w, h;
    auto p = pdf ? poppler_document_get_page(pdf, number) : nullptr;
    if (p)
        poppler_page_get_size(p, &w, &h);
    else if (image) {
        w = gdk_pixbuf_get_width(image);
        h = gdk_pixbuf_get_height(image);
    } else
        return;
    if (w > 0 && h > 0) {
        double scale = std::min(width / w, height / h);
        cairo_translate(cr, (width - w * scale) / 2, (height - h * scale) / 2);
        cairo_scale(cr, scale, scale);
        if (p) {
            cairo_set_source_rgb(cr, 1, 1, 1);
            cairo_rectangle(cr, 0, 0, w, h);
            cairo_fill(cr);
            if (print)
                poppler_page_render_for_printing(p, cr);
            else {
                renderPage(cr, p, number, w, h, scale);
                if (number == page) {
                    cairo_set_source_rgba(cr, 1, .74, 0, .4);
                    for (auto r : hits)
                        cairo_rectangle(cr, r.x1, h - r.y2, r.x2 - r.x1, r.y2 - r.y1);
                    cairo_fill(cr);
                }
            }
        } else {
            gdk_cairo_set_source_pixbuf(cr, image, 0, 0);
            cairo_paint(cr);
        }
    }
    if (p)
        g_object_unref(p);
}
void showPage(int n) {
    if (!count)
        return;
    page = std::clamp(n, 0, count - 1);
    gtk_widget_hide(empty);
    gtk_widget_show(viewport);
    gtk_widget_set_visible(side, pdf != nullptr);
    gtk_widget_set_visible(query, pdf != nullptr);
    gtk_widget_set_visible(previousButton, pdf != nullptr);
    gtk_widget_set_visible(nextButton, pdf != nullptr);
    gtk_widget_set_sensitive(previousButton, page > 0);
    gtk_widget_set_sensitive(nextButton, page + 1 < count);
    gtk_widget_set_visible(rotateButton, image != nullptr);
    hits.clear();
    gtk_widget_set_size_request(canvas, zoom ? int(gtk_widget_get_allocated_width(viewport) * zoom) : -1,
                                zoom ? int(gtk_widget_get_allocated_height(viewport) * zoom) : -1);
    gtk_widget_queue_draw(canvas);
    if (group != page / 10) {
        group = page / 10;
        gtk_container_foreach(
            GTK_CONTAINER(strip), +[](W w, gpointer) { gtk_widget_destroy(w); }, nullptr);
        for (int i = group * 10; pdf && i < std::min(count, group * 10 + 10); i++) {
            W b = button(strip, std::to_string(i + 1), [i] { showPage(i); });
            W draw = gtk_drawing_area_new();
            gtk_widget_set_size_request(draw, 84, 96);
            g_signal_connect(draw, "draw", G_CALLBACK(+[](W, cairo_t *cr, gpointer number) -> gboolean {
                                 paint(cr, GPOINTER_TO_INT(number), 84, 96);
                                 return true;
                             }),
                             GINT_TO_POINTER(i));
            gtk_button_set_image(GTK_BUTTON(b), draw);
            gtk_button_set_always_show_image(GTK_BUTTON(b), true);
            gtk_button_set_image_position(GTK_BUTTON(b), GTK_POS_TOP);
        }
        gtk_widget_show_all(strip);
    }
    auto rows = gtk_container_get_children(GTK_CONTAINER(strip));
    int i = 0;
    for (auto r = rows; r; r = r->next, ++i) {
        auto c = gtk_widget_get_style_context(GTK_WIDGET(r->data));
        if (i == page % 10)
            gtk_style_context_add_class(c, "current-page");
        else
            gtk_style_context_remove_class(c, "current-page");
    }
    g_list_free(rows);
    say(pdf ? "Page " + std::to_string(page + 1) + " of " + std::to_string(count)
            : std::to_string(gdk_pixbuf_get_width(image)) + " × " +
                  std::to_string(gdk_pixbuf_get_height(image)) + " px");
}
Worker loader;
struct Content {
    PopplerDocument *doc = nullptr;
    GdkPixbuf *pix = nullptr;
    GError *error = nullptr;
    ~Content() {
        g_clear_object(&doc);
        g_clear_object(&pix);
        g_clear_error(&error);
    }
};
void load(string path, string password = "") {
    if (path.empty())
        return;
    auto result = std::make_shared<Content>();
    loader.start([path, password, result](GCancellable *token) {
        auto file = g_file_new_for_commandline_arg(path.c_str());
        auto uri = take(g_file_get_uri(file));
        auto local = take(g_file_get_path(file));
        g_object_unref(file);
        if (take(g_utf8_strdown(local.c_str(), -1)).find(".pdf") != string::npos ||
            take(g_content_type_guess(local.c_str(), nullptr, 0, nullptr)) == "application/pdf") {
            result->doc = poppler_document_new_from_file(uri.c_str(), password.empty() ? nullptr : password.c_str(),
                                                          &result->error);
        } else {
            int w = 0, h = 0;
            gdk_pixbuf_get_file_info(local.c_str(), &w, &h);
            if (!g_cancellable_is_cancelled(token))
                result->pix = gdk_pixbuf_new_from_file_at_scale(local.c_str(), std::clamp(w, 1, 4096),
                                                               std::clamp(h, 1, 4096), true, &result->error);
        }
    }, [path, result] {
        if (g_error_matches(result->error, POPPLER_ERROR, POPPLER_ERROR_ENCRYPTED)) {
            auto password = prompt("PDF password", "", true);
            if (!password.empty())
                load(path, password);
            return;
        }
        if (result->error || (!result->doc && !result->pix)) {
            say(result->error ? result->error->message : "Unable to open document");
            return;
        }
        int pages = result->doc ? poppler_document_get_n_pages(result->doc) : 1;
        if (!pages) {
            say("Document has no pages");
            return;
        }
        cache.clear();
        g_clear_object(&pdf);
        g_clear_object(&image);
        pdf = result->doc;
        result->doc = nullptr;
        image = result->pix;
        result->pix = nullptr;
        count = pages;
        zoom = 0;
        gtk_header_bar_set_title(GTK_HEADER_BAR(header), take(g_path_get_basename(path.c_str())).c_str());
        group = lastHit = -1;
        showPage(0);
    });
}
void find() {
    auto word = text(query);
    if (!pdf || word.empty())
        return;
    int start = word == previous && lastHit == page ? page + 1 : page;
    for (int k = 0; k < count; k++) {
        int n = (start + k) % count;
        auto p = poppler_document_get_page(pdf, n);
        if (!p)
            continue;
        GList *found = poppler_page_find_text(p, word.c_str());
        g_object_unref(p);
        if (!found)
            continue;
        showPage(n);
        previous = word;
        lastHit = n;
        for (auto it = found; it; it = it->next)
            hits.push_back(*static_cast<PopplerRectangle *>(it->data));
        g_list_free_full(found, reinterpret_cast<GDestroyNotify>(poppler_rectangle_free));
        return;
    }
    hits.clear();
    gtk_widget_queue_draw(canvas);
    say("No match");
}
void printDocument() {
    if (!count)
        return;
    auto job = gtk_print_operation_new();
    gtk_print_operation_set_n_pages(job, count);
    gtk_print_operation_set_current_page(job, page);
    g_signal_connect(job, "draw-page",
                     G_CALLBACK(+[](GtkPrintOperation *, GtkPrintContext *c, int n, gpointer) {
                         paint(gtk_print_context_get_cairo_context(c), n, gtk_print_context_get_width(c),
                               gtk_print_context_get_height(c), true);
                     }),
                     nullptr);
    GError *e = nullptr;
    gtk_print_operation_run(job, GTK_PRINT_OPERATION_ACTION_PRINT_DIALOG, GTK_WINDOW(window), &e);
    failed(e);
    g_object_unref(job);
}
int main(int argc, char **argv) {
    init("Preview", "preview");
    auto open = [] { load(choose()); };
    iconButton(tools, "document-open-symbolic", "Open", open);
    bindKey("<Ctrl>o", open);
    iconButton(trailing, "document-print-symbolic", "Print", printDocument);
    bindKey("<Ctrl>p", printDocument);
    for (int d : {-1, 1}) {
        auto f = [=] { showPage(page + d); };
        (d < 0 ? previousButton : nextButton) =
            iconButton(tools, d < 0 ? "go-previous-symbolic" : "go-next-symbolic",
                       d < 0 ? "Previous page" : "Next page", f);
        bindKey(d < 0 ? "Page_Up" : "Page_Down", f);
    }
    query = entry(trailing, "Find in PDF", false);
    gtk_entry_set_icon_from_icon_name(GTK_ENTRY(query), GTK_ENTRY_ICON_PRIMARY, "edit-find-symbolic");
    on(query, "activate", find);
    auto zoomGroup = cluster(tools);
    bindKey("<Ctrl>f", [] { gtk_widget_grab_focus(query); });
    for (double factor : {.8, 0., 1.25})
        iconButton(zoomGroup,
                   factor == 0  ? "zoom-fit-best-symbolic"
                   : factor < 1 ? "zoom-out-symbolic"
                                : "zoom-in-symbolic",
                   factor == 0  ? "Fit"
                   : factor < 1 ? "Zoom out"
                                : "Zoom in",
                   [=] {
                       zoom = factor ? std::clamp((zoom ? zoom : 1) * factor, 1., 8.) : 0;
                       showPage(page);
                   });
    rotateButton = iconButton(trailing, "object-rotate-right-symbolic", "Rotate", [] {
        if (image) {
            auto p = gdk_pixbuf_rotate_simple(image, GDK_PIXBUF_ROTATE_CLOCKWISE);
            if (p) {
                g_object_unref(image);
                image = p;
                showPage(0);
            }
        }
    });
    bindKey("<Ctrl>0", [] {
        zoom = 0;
        showPage(page);
    });
    bindKey("<Ctrl>equal", [] {
        zoom = std::min(8., (zoom ? zoom : 1) * 1.25);
        showPage(page);
    });
    bindKey("<Ctrl>minus", [] {
        zoom = std::max(1., zoom * .8);
        showPage(page);
    });
    W row = add(body, box(), true);
    strip = box(true);
    side = styled(add(row, scroll(strip)), "thumbnails");
    gtk_widget_set_size_request(side, 145, -1);
    canvas = gtk_drawing_area_new();
    viewport = add(row, scroll(canvas), true);
    g_signal_connect(canvas, "draw", G_CALLBACK(+[](W w, cairo_t *cr, gpointer) -> gboolean {
                         paint(cr, page, gtk_widget_get_allocated_width(w),
                               gtk_widget_get_allocated_height(w));
                         return true;
                     }),
                     nullptr);
    empty = add(row, styled(box(true), "empty-state"), true);
    gtk_widget_set_halign(empty, GTK_ALIGN_CENTER);
    gtk_widget_set_valign(empty, GTK_ALIGN_CENTER);
    auto mark = add(empty, glyph("tidelight-preview"));
    gtk_image_set_pixel_size(GTK_IMAGE(mark), 80);
    add(empty, styled(gtk_label_new("Open a picture or PDF"), "app-title"));
    styled(button(empty, "Choose file…", open), "suggested-action");
    gtk_widget_show_all(window);
    for (W w : {side, viewport, query, previousButton, nextButton, rotateButton, empty})
        gtk_widget_set_no_show_all(w, true);
    for (W w : {side, viewport, query, previousButton, nextButton, rotateButton})
        gtk_widget_hide(w);
    if (argc > 1)
        load(argv[1]);
    command("File", "Open…", open, "<Ctrl>o");
    command("File", "Print…", printDocument, "<Ctrl>p");
    command(
        "View", "Fit to window",
        [] {
            zoom = 0;
            showPage(page);
        },
        "<Ctrl>0");
    command(
        "View", "Zoom in",
        [] {
            zoom = std::min(8., (zoom ? zoom : 1) * 1.25);
            showPage(page);
        },
        "<Ctrl>equal");
    command(
        "View", "Zoom out",
        [] {
            zoom = std::max(1., zoom * .8);
            showPage(page);
        },
        "<Ctrl>minus");
    return run();
}
