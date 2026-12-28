#include "ui.hpp"
#include <csignal>
#include <fcntl.h>
#include <unistd.h>
W canvas, delay, monitors, mode, recordButton;
GdkPixbuf *shot = nullptr;
GSubprocess *recorder = nullptr;
double scale = 1, left = 0, top = 0, x0 = 0, startY = 0, x1 = 0, endY = 0;
bool dragging = false;
string output;
void mark(cairo_t *cr) {
    cairo_set_source_rgb(cr, 1, .16, .1);
    cairo_set_line_width(cr, 4 / scale);
    if (indexOf(mode) == 2) {
        cairo_move_to(cr, x0, startY);
        cairo_line_to(cr, x1, endY);
    } else
        cairo_rectangle(cr, x0, startY, x1 - x0, endY - startY);
    cairo_stroke(cr);
}
void point(double x, double y) {
    x1 = std::clamp((x - left) / scale, 0., double(gdk_pixbuf_get_width(shot)));
    endY = std::clamp((y - top) / scale, 0., double(gdk_pixbuf_get_height(shot)));
}
void apply() {
    dragging = false;
    int w = gdk_pixbuf_get_width(shot), h = gdk_pixbuf_get_height(shot);
    GdkPixbuf *next = nullptr;
    if (indexOf(mode) == 0) {
        int width = std::abs(x1 - x0), height = std::abs(endY - startY);
        if (width && height)
            next =
                gdk_pixbuf_new_subpixbuf(shot, std::min(x0, x1), std::min(startY, endY), width, height);
    } else {
        auto surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, w, h);
        auto cr = cairo_create(surface);
        gdk_cairo_set_source_pixbuf(cr, shot, 0, 0);
        cairo_paint(cr);
        mark(cr);
        cairo_destroy(cr);
        next = gdk_pixbuf_get_from_surface(surface, 0, 0, w, h);
        cairo_surface_destroy(surface);
    }
    if (next) {
        g_object_unref(shot);
        shot = next;
    }
    gtk_widget_queue_draw(canvas);
}
bool wayland() {
    return g_getenv("HYPRLAND_INSTANCE_SIGNATURE") && g_getenv("WAYLAND_DISPLAY");
}
GSubprocess *captureProcess(GSubprocessLauncher *launcher, const string &kind, GError **error) {
    GdkRectangle rect{};
    auto monitor = gdk_display_get_monitor(gdk_display_get_default(), indexOf(monitors));
    if (monitor)
        gdk_monitor_get_geometry(monitor, &rect);
    return g_subprocess_launcher_spawn(launcher, error, "/usr/lib/tidelight/wayland-capture",
                                       kind.c_str(), std::to_string(rect.x).c_str(),
                                       std::to_string(rect.y).c_str(), nullptr);
}
GdkPixbuf *snapshot(const string &kind) {
    if (wayland()) {
        auto launcher = g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_STDOUT_PIPE);
        auto process = captureProcess(launcher, kind, nullptr);
        g_object_unref(launcher);
        if (!process)
            return nullptr;
        auto stream = g_subprocess_get_stdout_pipe(process);
        auto image = gdk_pixbuf_new_from_stream(stream, nullptr, nullptr);
        g_input_stream_close(stream, nullptr, nullptr);
        if (!g_subprocess_wait_check(process, nullptr, nullptr))
            g_clear_object(&image);
        g_object_unref(process);
        return image;
    }
    GdkWindow *root = gdk_get_default_root_window();
    GdkWindow *source = kind == "window" ? gdk_screen_get_active_window(gdk_screen_get_default()) : root;
    GdkPixbuf *next = nullptr;
    if (source) {
        GdkRectangle rect{0, 0, gdk_window_get_width(source), gdk_window_get_height(source)};
        if (kind == "monitor") {
            auto m = gdk_display_get_monitor(gdk_display_get_default(), indexOf(monitors));
            if (m)
                gdk_monitor_get_geometry(m, &rect);
        }
        next = gdk_pixbuf_get_from_window(source, rect.x, rect.y, rect.width, rect.height);
        if (kind == "window")
            g_object_unref(source);
    }
    return next;
}
void capture(string kind) {
    auto next = snapshot(kind);
    if (next) {
        g_clear_object(&shot);
        shot = next;
        dragging = false;
        gtk_combo_box_set_active(GTK_COMBO_BOX(mode), kind == "area" ? 0 : 1);
        say(kind == "area" ? "Drag across the preview to crop the selection"
                           : "Drag in the preview to annotate or crop • PNG");
    } else
        say("No window available. Try a delay and focus the target window.");
    gtk_widget_queue_draw(canvas);
    gtk_widget_show_all(window);
    gtk_window_present(GTK_WINDOW(window));
}
void schedule(string kind) {
    gtk_widget_hide(window);
    g_timeout_add(
        400 + 1000 * gtk_spin_button_get_value_as_int(GTK_SPIN_BUTTON(delay)),
        +[](gpointer data) -> gboolean {
            std::unique_ptr<string> kind(static_cast<string *>(data));
            capture(*kind);
            return false;
        },
        new string(kind));
}
void record() {
    if (recorder) {
        g_subprocess_send_signal(recorder, SIGINT);
        gtk_widget_set_sensitive(recordButton, false);
        return;
    }
    output = choose(true, "Recording.webm");
    if (output.empty())
        return;
    // Keep user paths out of the GStreamer pipeline grammar.
    int fd = open(output.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    if (fd < 0) {
        say("Choose a new filename in a writable directory.");
        return;
    }
    auto launcher = g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_NONE);
    g_subprocess_launcher_take_stdout_fd(launcher, fd);
    GError *e = nullptr;
    recorder = wayland() ? captureProcess(launcher, "record", &e) : g_subprocess_launcher_spawn(
        launcher, &e, "/usr/bin/gst-launch-1.0", "-q", "-e", "ximagesrc", "use-damage=false", "!",
        "video/x-raw,framerate=20/1", "!", "videoconvert", "!", "vp8enc", "deadline=1", "threads=2", "!",
        "webmmux", "streamable=true", "!", "fdsink", "fd=1", nullptr);
    g_object_unref(launcher);
    if (failed(e)) {
        unlink(output.c_str());
        return;
    }
    gtk_button_set_label(GTK_BUTTON(recordButton), "Stop");
    say(wayland() ? "Recording selected display • click Stop to finish"
                  : "Recording all displays • restore this window to stop");
    if (!wayland())
        gtk_window_iconify(GTK_WINDOW(window));
    g_subprocess_wait_async(
        recorder, nullptr,
        +[](GObject *proc, GAsyncResult *result, gpointer) {
            GError *e = nullptr;
            g_subprocess_wait_finish(G_SUBPROCESS(proc), result, &e);
            if (!failed(e)) {
                bool ok = g_subprocess_get_successful(recorder);
                say(ok ? "Recording ended • " + output
                       : "Recording failed. Choose a new filename and check screen capture.");
            }
            g_clear_object(&recorder);
            gtk_button_set_label(GTK_BUTTON(recordButton), "Record");
            gtk_widget_set_sensitive(recordButton, true);
            gtk_window_present(GTK_WINDOW(window));
        },
        nullptr);
}
int main(int argc, char **argv) {
    init("Screenshot", "screenshot", 910, 550);
    W captureGroup = cluster(tools);
    for (string s : {"screen", "window", "area"})
        iconButton(captureGroup,
                   s == "screen"   ? "video-display-symbolic"
                   : s == "window" ? "window-new-symbolic"
                                   : "edit-select-all-symbolic",
                   s == "screen"   ? "All displays"
                   : s == "window" ? "Window"
                                   : "Area",
                   [=] { schedule(s); });
    vector<string> names;
    for (int i = 0; i < gdk_display_get_n_monitors(gdk_display_get_default()); i++)
        names.push_back("Display " + std::to_string(i + 1));
    W options = overflow(tools, "Display and delay", "preferences-system-symbolic");
    monitors = combo(options, names);
    item(options, "Capture selected display", [] { schedule("monitor"); });
    divider(options);
    add(options, gtk_label_new("Capture delay in seconds"));
    delay = add(options, gtk_spin_button_new_with_range(0, 60, 1));
    W row = trailing;
    mode = combo(row, {"Crop", "Rectangle", "Line"});
    auto copy = [] {
        if (shot) {
            auto c = gtk_clipboard_get(GDK_SELECTION_CLIPBOARD);
            gtk_clipboard_set_image(c, shot);
            gtk_clipboard_store(c);
            say("Copied");
        }
    };
    auto save = [] {
        if (!shot)
            return;
        auto path = choose(true, "Screenshot.png");
        if (path.empty())
            return;
        GError *e = nullptr;
        gdk_pixbuf_save(shot, path.c_str(), "png", &e, nullptr);
        if (!failed(e))
            say("Saved " + path);
    };
    iconButton(row, "edit-copy-symbolic", "Copy screenshot", copy);
    styled(button(row, "Save PNG", save), "suggested-action");
    bindKey("<Ctrl>c", copy);
    bindKey("<Ctrl>s", save);
    recordButton = styled(button(tools, "Record", record), "record");
    canvas = add(body, styled(gtk_drawing_area_new(), "capture"), true);
    gtk_widget_set_margin_top(canvas, 12);
    gtk_widget_set_margin_bottom(canvas, 12);
    gtk_widget_add_events(canvas,
                          GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK | GDK_POINTER_MOTION_MASK);
    g_signal_connect(canvas, "draw", G_CALLBACK(+[](W w, cairo_t *cr, gpointer) -> gboolean {
                         if (!shot)
                             return false;
                         double width = gtk_widget_get_allocated_width(w);
                         double height = gtk_widget_get_allocated_height(w);
                         scale = std::min(width / gdk_pixbuf_get_width(shot),
                                          height / gdk_pixbuf_get_height(shot));
                         left = (width - scale * gdk_pixbuf_get_width(shot)) / 2;
                         top = (height - scale * gdk_pixbuf_get_height(shot)) / 2;
                         cairo_translate(cr, left, top);
                         cairo_scale(cr, scale, scale);
                         gdk_cairo_set_source_pixbuf(cr, shot, 0, 0);
                         cairo_paint(cr);
                         if (dragging)
                             mark(cr);
                         return true;
                     }),
                     nullptr);
    g_signal_connect(canvas, "button-press-event",
                     G_CALLBACK(+[](W, GdkEventButton *e, gpointer) -> gboolean {
                         if (!shot || e->button != 1)
                             return false;
                         point(e->x, e->y);
                         x0 = x1;
                         startY = endY;
                         dragging = true;
                         return true;
                     }),
                     nullptr);
    g_signal_connect(canvas, "motion-notify-event",
                     G_CALLBACK(+[](W, GdkEventMotion *e, gpointer) -> gboolean {
                         if (dragging) {
                             point(e->x, e->y);
                             gtk_widget_queue_draw(canvas);
                         }
                         return dragging;
                     }),
                     nullptr);
    g_signal_connect(canvas, "button-release-event",
                     G_CALLBACK(+[](W, GdkEventButton *e, gpointer) -> gboolean {
                         if (dragging) {
                             point(e->x, e->y);
                             apply();
                         }
                         return true;
                     }),
                     nullptr);
    g_signal_connect(window, "delete-event", G_CALLBACK(+[](W, GdkEvent *, gpointer) -> gboolean {
                         if (!recorder)
                             return false;
                         say("Stop recording before closing");
                         return true;
                     }),
                     nullptr);
    capture(argc > 1 ? argv[1] : "screen");
    command("File", "Capture all displays", [] { schedule("screen"); });
    command("File", "Capture window", [] { schedule("window"); });
    command("File", "Capture area", [] { schedule("area"); });
    command("File", "Save PNG…", save, "<Ctrl>s");
    command("Edit", "Copy screenshot", copy, "<Ctrl>c");
    return run();
}
