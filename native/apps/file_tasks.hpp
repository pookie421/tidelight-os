#pragma once
#include "file_operations.hpp"
#include "ui.hpp"
#include <future>
#include <mutex>

namespace fileui {
using fileops::Conflict;

inline void properties(const fileops::Report &result) {
    auto dialog = gtk_dialog_new_with_buttons("Properties", GTK_WINDOW(window), GTK_DIALOG_MODAL,
                                               "Close", GTK_RESPONSE_CLOSE, nullptr);
    gtk_window_set_default_size(GTK_WINDOW(dialog), 480, 372);
    auto area = gtk_dialog_get_content_area(GTK_DIALOG(dialog));
    auto scroller = gtk_scrolled_window_new(nullptr, nullptr);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroller), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    gtk_box_pack_start(GTK_BOX(area), scroller, true, true, 0);
    auto grid = gtk_grid_new();
    gtk_container_set_border_width(GTK_CONTAINER(grid), 20);
    gtk_grid_set_column_spacing(GTK_GRID(grid), 22);
    gtk_grid_set_row_spacing(GTK_GRID(grid), 12);
    gtk_container_add(GTK_CONTAINER(scroller), grid);
    int row = 0;
    for (auto &[key, value] : result.properties) {
        auto title = styled(gtk_label_new(key.c_str()), "muted");
        gtk_widget_set_halign(title, GTK_ALIGN_START);
        gtk_widget_set_valign(title, GTK_ALIGN_START);
        gtk_grid_attach(GTK_GRID(grid), title, 0, row, 1, 1);
        auto item = gtk_label_new(value.c_str());
        gtk_widget_set_hexpand(item, true);
        gtk_widget_set_valign(item, GTK_ALIGN_START);
        gtk_label_set_xalign(GTK_LABEL(item), 0);
        gtk_label_set_selectable(GTK_LABEL(item), true);
        gtk_label_set_max_width_chars(GTK_LABEL(item), 44);
        gtk_label_set_line_wrap_mode(GTK_LABEL(item), PANGO_WRAP_WORD_CHAR);
        gtk_label_set_line_wrap(GTK_LABEL(item), true);
        gtk_grid_attach(GTK_GRID(grid), item, 1, row++, 1, 1);
    }
    gtk_widget_show_all(dialog);
    gtk_dialog_run(GTK_DIALOG(dialog));
    gtk_widget_destroy(dialog);
}

// The worker never accesses GTK. Keep its parent alive until GIO has finished
// cancelling, even if the user closes the progress window during a transfer.
class Task {
    fileops::Object<GCancellable> cancel = fileops::own(g_cancellable_new());
    W dialog, caption, bar;
    GMainLoop *loop = g_main_loop_new(nullptr, false);
    std::mutex mutex;
    string name, collision;
    goffset count = 0, total = 0;
    std::promise<Conflict> *pending = nullptr;
    fileops::Report result;
    string failure;
    bool stopped = false;
    gint64 started = g_get_monotonic_time();

    Conflict resolve(const string &item) {
        std::promise<Conflict> answer;
        auto future = answer.get_future();
        {
            std::lock_guard guard(mutex);
            pending = &answer;
            collision = item;
        }
        return future.get();
    }
    Conflict askConflict(const string &item) {
        if (g_cancellable_is_cancelled(cancel.get()))
            return Conflict::Cancel;
        auto parent = gtk_widget_get_visible(dialog) ? dialog : window;
        auto prompt = gtk_message_dialog_new(GTK_WINDOW(parent), GTK_DIALOG_MODAL, GTK_MESSAGE_QUESTION,
                                             GTK_BUTTONS_CANCEL, "“%s” already exists", item.c_str());
        gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(prompt),
            "Keep both to give the incoming item a new name, or skip this item.");
        gtk_dialog_add_button(GTK_DIALOG(prompt), "Skip", GTK_RESPONSE_REJECT);
        styled(gtk_dialog_add_button(GTK_DIALOG(prompt), "Keep Both", GTK_RESPONSE_ACCEPT), "suggested-action");
        gtk_dialog_set_default_response(GTK_DIALOG(prompt), GTK_RESPONSE_ACCEPT);
        int code = gtk_dialog_run(GTK_DIALOG(prompt));
        gtk_widget_destroy(prompt);
        if (code == GTK_RESPONSE_ACCEPT)
            return Conflict::KeepBoth;
        return code == GTK_RESPONSE_REJECT ? Conflict::Skip : Conflict::Cancel;
    }
    void refresh() {
        std::unique_lock guard(mutex);
        if (pending) {
            auto promise = pending;
            pending = nullptr;
            auto item = collision;
            guard.unlock();
            promise->set_value(askConflict(item));
            return;
        }
        if (g_get_monotonic_time() - started < 300000)
            return;
        gtk_label_set_text(GTK_LABEL(caption), name.c_str());
        if (total > 0)
            gtk_progress_bar_set_fraction(GTK_PROGRESS_BAR(bar), std::clamp(double(count) / total, 0., 1.));
        else
            gtk_progress_bar_pulse(GTK_PROGRESS_BAR(bar));
        if (!gtk_widget_get_visible(dialog))
            gtk_widget_show_all(dialog);
    }
public:
    explicit Task(const char *title) {
        dialog = gtk_dialog_new_with_buttons(title, GTK_WINDOW(window), GTK_DIALOG_MODAL,
                                             "Cancel", GTK_RESPONSE_CANCEL, nullptr);
        auto area = gtk_dialog_get_content_area(GTK_DIALOG(dialog));
        gtk_container_set_border_width(GTK_CONTAINER(area), 18);
        gtk_box_set_spacing(GTK_BOX(area), 12);
        caption = add(area, gtk_label_new(""));
        gtk_label_set_ellipsize(GTK_LABEL(caption), PANGO_ELLIPSIZE_MIDDLE);
        gtk_label_set_max_width_chars(GTK_LABEL(caption), 42);
        bar = add(area, gtk_progress_bar_new());
        gtk_widget_set_size_request(bar, 320, -1);
        g_signal_connect(dialog, "delete-event", G_CALLBACK(gtk_widget_hide_on_delete), nullptr);
        g_signal_connect(dialog, "response", G_CALLBACK(+[](W w, int, Task *self) {
            g_cancellable_cancel(self->cancel.get());
            gtk_dialog_set_response_sensitive(GTK_DIALOG(w), GTK_RESPONSE_CANCEL, false);
            gtk_window_set_title(GTK_WINDOW(w), "Stopping…");
        }), this);
    }
    ~Task() {
        gtk_widget_destroy(dialog);
        g_main_loop_unref(loop);
    }
    bool run(const fileops::Job &job) {
        auto guard = g_signal_connect(window, "delete-event", G_CALLBACK(gtk_true), nullptr);
        gtk_widget_set_sensitive(window, false);
        auto timer = g_timeout_add(80, +[](gpointer ptr) -> gboolean {
            static_cast<Task *>(ptr)->refresh();
            return true;
        }, this);
        auto task = g_task_new(nullptr, nullptr, +[](GObject *, GAsyncResult *, gpointer ptr) {
            g_main_loop_quit(static_cast<Task *>(ptr)->loop);
        }, this);
        struct Work { Task *self; const fileops::Job *job; } work{this, &job};
        g_task_set_task_data(task, &work, nullptr);
        g_task_run_in_thread(task, +[](GTask *task, gpointer, gpointer data, GCancellable *) {
            auto &work = *static_cast<Work *>(data);
            auto self = work.self;
            try {
                fileops::Operations engine(self->cancel.get(),
                    [self](const string &item) { return self->resolve(item); },
                    [self](const string &item, goffset count, goffset total) {
                        std::lock_guard guard(self->mutex);
                        self->name = item;
                        self->count = count;
                        self->total = total;
                    });
                engine.run(*work.job, self->result);
            } catch (const fileops::Cancelled &) {
                self->stopped = true;
            } catch (const std::exception &error) {
                self->failure = error.what();
            }
            g_task_return_boolean(task, true);
        });
        g_object_unref(task);
        g_main_loop_run(loop);
        g_source_remove(timer);
        gtk_widget_hide(dialog);
        gtk_widget_set_sensitive(window, true);
        g_signal_handler_disconnect(window, guard);
        if (!failure.empty()) {
            auto message = gtk_message_dialog_new(GTK_WINDOW(window), GTK_DIALOG_MODAL, GTK_MESSAGE_ERROR,
                                                  GTK_BUTTONS_CLOSE, "Could not finish the operation");
            gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(message), "%s", failure.c_str());
            gtk_dialog_run(GTK_DIALOG(message));
            gtk_widget_destroy(message);
            return false;
        }
        if (stopped)
            say("Cancelled. Completed items have been kept.");
        else if (result.skipped)
            say(std::to_string(result.skipped) + " skipped");
        else if (job.action == fileops::Action::Properties)
            properties(result);
        return !stopped && !result.skipped;
    }
};

inline bool execute(fileops::Action action, const vector<string> &files, const string &destination = "") {
    using Op = fileops::Action;
    const char *title = action == Op::Copy ? "Copying" : action == Op::Move ? "Moving"
                        : action == Op::Trash ? "Moving to Trash" : action == Op::Restore ? "Restoring"
                        : action == Op::Rename ? "Renaming" : action == Op::NewFolder ? "Creating Folder"
                        : "Reading Properties";
    return Task(title).run({action, files, destination});
}
} // namespace fileui
