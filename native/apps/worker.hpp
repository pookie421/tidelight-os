#pragma once
#include "ui.hpp"

// Finish on the creating main context. Cancelling suppresses delivery even if
// a decoder cannot interrupt the underlying read. Never touch GTK in work.
class Worker {
    GCancellable *token = nullptr;

  public:
    Worker() = default;
    Worker(const Worker &) = delete;
    Worker &operator=(const Worker &) = delete;
    ~Worker() { cancel(); }
    void cancel() {
        if (token)
            g_cancellable_cancel(token);
        g_clear_object(&token);
    }
    void start(std::function<void(GCancellable *)> work, Action done) {
        cancel();
        token = g_cancellable_new();
        struct Job {
            std::function<void(GCancellable *)> work;
            Action done;
        };
        auto task = g_task_new(nullptr, token, +[](GObject *, GAsyncResult *result, gpointer) {
            auto task = G_TASK(result);
            if (!g_cancellable_is_cancelled(g_task_get_cancellable(task)))
                static_cast<Job *>(g_task_get_task_data(task))->done();
        }, nullptr);
        g_task_set_task_data(task, new Job{std::move(work), std::move(done)},
                             +[](gpointer p) { delete static_cast<Job *>(p); });
        g_task_run_in_thread(task, +[](GTask *task, gpointer, gpointer data, GCancellable *token) {
            if (!g_cancellable_is_cancelled(token))
                static_cast<Job *>(data)->work(token);
            g_task_return_boolean(task, true);
        });
        g_object_unref(task);
    }
};
