#include "ui.hpp"
#include <poppler.h>
PopplerDocument *pdf = nullptr;
GdkPixbuf *image = nullptr;
W canvas, viewport, strip, query;
int page = 0, count = 0, group = -1;
double zoom = 0;
string previous;
int lastHit = -1;
vector<PopplerRectangle> hits;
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
                poppler_page_render(p, cr);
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
    say(pdf ? "Page " + std::to_string(page + 1) + " of " + std::to_string(count)
            : "Image • decoded at up to 4096 px per side");
}
void load(string path) {
    if (path.empty())
        return;
    GError *e = nullptr;
    PopplerDocument *doc = nullptr;
    GdkPixbuf *pix = nullptr;
    auto file = g_file_new_for_commandline_arg(path.c_str());
    auto uri = take(g_file_get_uri(file));
    path = take(g_file_get_path(file));
    g_object_unref(file);
    if (take(g_utf8_strdown(path.c_str(), -1)).find(".pdf") != string::npos ||
        take(g_content_type_guess(path.c_str(), nullptr, 0, nullptr)) == "application/pdf") {
        doc = poppler_document_new_from_file(uri.c_str(), nullptr, &e);
        while (g_error_matches(e, POPPLER_ERROR, POPPLER_ERROR_ENCRYPTED)) {
            g_clear_error(&e);
            auto password = prompt("PDF password", "", true);
            if (password.empty())
                return;
            doc = poppler_document_new_from_file(uri.c_str(), password.c_str(), &e);
        }
    } else {
        int w = 0, h = 0;
        gdk_pixbuf_get_file_info(path.c_str(), &w, &h);
        pix = gdk_pixbuf_new_from_file_at_scale(path.c_str(), std::clamp(w, 1, 4096),
                                                std::clamp(h, 1, 4096), true, &e);
    }
    if (failed(e))
        return;
    g_clear_object(&pdf);
    g_clear_object(&image);
    pdf = doc;
    image = pix;
    count = pdf ? poppler_document_get_n_pages(pdf) : 1;
    zoom = 0;
    group = -1;
    lastHit = -1;
    showPage(0);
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
    button(tools, "Open", open);
    bindKey("<Ctrl>o", open);
    button(tools, "Print", printDocument);
    bindKey("<Ctrl>p", printDocument);
    for (int d : {-1, 1}) {
        auto f = [=] { showPage(page + d); };
        button(tools, d < 0 ? "Previous" : "Next", f);
        bindKey(d < 0 ? "Page_Up" : "Page_Down", f);
    }
    query = entry(tools, "Search PDF");
    on(query, "activate", find);
    button(tools, "Find", find);
    bindKey("<Ctrl>f", [] { gtk_widget_grab_focus(query); });
    for (double factor : {.8, 0., 1.25})
        button(tools,
               factor == 0  ? "Fit"
               : factor < 1 ? "−"
                            : "+",
               [=] {
                   zoom = factor ? std::clamp((zoom ? zoom : 1) * factor, 1., 8.) : 0;
                   showPage(page);
               });
    button(tools, "Rotate", [] {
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
    W side = add(row, scroll(strip));
    gtk_widget_set_size_request(side, 145, -1);
    canvas = gtk_drawing_area_new();
    viewport = add(row, scroll(canvas), true);
    g_signal_connect(canvas, "draw", G_CALLBACK(+[](W w, cairo_t *cr, gpointer) -> gboolean {
                         paint(cr, page, gtk_widget_get_allocated_width(w),
                               gtk_widget_get_allocated_height(w));
                         return true;
                     }),
                     nullptr);
    if (argc > 1)
        load(argv[1]);
    return run();
}
