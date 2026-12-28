#pragma once
// Blocking GIO operations. The GTK front end runs these on a worker thread.
#include <gio/gio.h>
#include <filesystem>
#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace fileops {
using std::string;
using std::vector;
template <typename T> using Object = std::unique_ptr<T, decltype(&g_object_unref)>;
template <typename T> Object<T> own(T *p) { return {p, g_object_unref}; }
using File = Object<GFile>;
inline string takeString(char *value) {
    string s = value ? value : "";
    g_free(value);
    return s;
}
inline File uri(const string &value) {
    if (!g_uri_peek_scheme(value.c_str()))
        throw std::runtime_error("A file location is missing or invalid.");
    return own(g_file_new_for_uri(value.c_str()));
}
inline string location(GFile *file) { return takeString(g_file_get_parse_name(file)); }
inline string base(GFile *file) { return takeString(g_file_get_basename(file)); }
inline string label(GFile *file) { return takeString(g_filename_display_name(base(file).c_str())); }
inline void validName(const string &name) {
    if (name.empty() || name == "." || name == ".." || name.find('/') != string::npos ||
        name.find('\0') != string::npos)
        throw std::runtime_error("Enter one name without a slash.");
}

struct Cancelled {};
struct Error {
    GError *value = nullptr;
    ~Error() { g_clear_error(&value); }
    bool is(GIOErrorEnum code) const { return g_error_matches(value, G_IO_ERROR, code); }
    void check() const {
        if (is(G_IO_ERROR_CANCELLED))
            throw Cancelled{};
        if (value)
            throw std::runtime_error(value->message);
    }
};

enum class Action { Copy, Move, Trash, Restore, NewFolder, Rename, Properties };
enum class Conflict { Cancel, Skip, KeepBoth };
struct Job {
    Action action;
    vector<string> sources;
    string destination; // folder URI for transfers, display name for Rename/NewFolder
};
struct Report {
    size_t done = 0, skipped = 0;
    vector<std::pair<string, string>> properties;
};
using Progress = std::function<void(const string &, goffset, goffset)>;
using Resolve = std::function<Conflict(const string &)>;

class Operations {
    GCancellable *cancel;
    Resolve resolve;
    Progress progress;
    string current;
    static constexpr auto flags = G_FILE_COPY_NOFOLLOW_SYMLINKS;
    void checkpoint() {
        if (g_cancellable_is_cancelled(cancel))
            throw Cancelled{};
    }
    static void bytes(goffset count, goffset total, gpointer data) {
        auto &self = *static_cast<Operations *>(data);
        if (self.progress)
            self.progress(self.current, count, total);
    }
    Object<GFileInfo> info(GFile *file, const char *attrs) {
        Error e;
        auto result = own(g_file_query_info(file, attrs, G_FILE_QUERY_INFO_NOFOLLOW_SYMLINKS, cancel, &e.value));
        e.check();
        return result;
    }
    bool exists(GFile *file) {
        Error e;
        auto result = own(g_file_query_info(file, "standard::type", G_FILE_QUERY_INFO_NOFOLLOW_SYMLINKS,
                                            cancel, &e.value));
        if (e.is(G_IO_ERROR_NOT_FOUND))
            return false;
        e.check();
        return true;
    }
    // Check physical parents too. A bookmark or symlink may lead back into the source.
    static void checkParent(GFile *source, GFile *parent) {
        if (g_file_equal(source, parent) || g_file_has_prefix(parent, source))
            throw std::runtime_error("A folder cannot go inside itself.");
        if (g_file_is_native(source) && g_file_is_native(parent)) {
            namespace fs = std::filesystem;
            auto from = fs::canonical(takeString(g_file_get_path(source)));
            auto into = fs::canonical(takeString(g_file_get_path(parent)));
            auto relative = into.lexically_relative(from);
            if (!relative.empty() && *relative.begin() != "..")
                throw std::runtime_error("A folder cannot go inside itself.");
        }
    }
    File target(GFile *source, GFile *parent, const string &name, bool directory, bool move) {
        validName(name);
        auto dest = own(g_file_get_child(parent, name.c_str()));
        if (move && g_file_equal(source, dest.get()))
            return own<GFile>(nullptr);
        if (!exists(dest.get()))
            return dest;
        switch (resolve ? resolve(label(dest.get())) : Conflict::Cancel) {
        case Conflict::Cancel:
            throw Cancelled{};
        case Conflict::Skip:
            return own<GFile>(nullptr);
        case Conflict::KeepBoth:
            break;
        }
        auto pos = name.find_last_of('.');
        if (directory || pos == string::npos || pos == 0)
            pos = name.size();
        for (int n = 1; ; ++n) {
            checkpoint();
            string suffix = n == 1 ? " (copy)" : " (copy " + std::to_string(n) + ")";
            auto candidate = name.substr(0, pos) + suffix + name.substr(pos);
            dest = own(g_file_get_child(parent, candidate.c_str()));
            if (!exists(dest.get()))
                return dest;
        }
    }
    void copyFile(GFile *source, GFile *dest, GFile *parent) {
        Error e;
        if (!g_file_is_native(dest)) {
            g_file_copy(source, dest, flags, cancel, bytes, this, &e.value);
            e.check();
            return;
        }
        // Publish a local copy only after it is complete. Never overwrite an existing entry.
        auto name = ".tidelight-" + takeString(g_uuid_string_random());
        auto stage = own(g_file_get_child(parent, name.c_str()));
        if (g_file_copy(source, stage.get(), flags, cancel, bytes, this, &e.value)) {
            if (g_file_move(stage.get(), dest, GFileCopyFlags(flags | G_FILE_COPY_NO_FALLBACK_FOR_MOVE),
                            cancel, nullptr, nullptr, &e.value))
                return;
            g_file_delete(stage.get(), nullptr, nullptr);
        } else if (!e.is(G_IO_ERROR_EXISTS)) {
            g_file_delete(stage.get(), nullptr, nullptr);
        }
        e.check();
    }
    bool transfer(GFile *source, GFile *parent, const string &name, bool move, unsigned depth = 0) {
        checkpoint();
        if (depth > 128)
            throw std::runtime_error("This folder tree is too deep to transfer safely.");
        auto meta = info(source, "standard::type,unix::mode");
        auto kind = g_file_info_get_file_type(meta.get());
        bool directory = kind == G_FILE_TYPE_DIRECTORY;
        if (directory)
            checkParent(source, parent);
        auto dest = target(source, parent, name, directory, move);
        if (!dest)
            return false;
        checkpoint();
        current = label(source);
        bytes(0, 0, this);
        if (move) {
            Error e;
            // Prefer the backend's native move, including Trash restore and rename.
            bool local = g_file_is_native(source) && g_file_is_native(dest.get());
            auto options = directory || local ? GFileCopyFlags(flags | G_FILE_COPY_NO_FALLBACK_FOR_MOVE) : flags;
            if (g_file_move(source, dest.get(), options, cancel, bytes, this, &e.value))
                return true;
            if ((!directory && !local) || !(e.is(G_IO_ERROR_NOT_SUPPORTED) || e.is(G_IO_ERROR_WOULD_RECURSE)))
                e.check();
        }
        if (!directory) {
            if (kind != G_FILE_TYPE_REGULAR && kind != G_FILE_TYPE_SYMBOLIC_LINK)
                throw std::runtime_error("Cannot copy this type of file.");
            copyFile(source, dest.get(), parent);
            // For cross-device moves, keep the source until the staged copy is published.
            if (move) {
                Error removal;
                g_file_delete(source, cancel, &removal.value);
                removal.check();
            }
            return true;
        }
        Error e;
        auto children = own(g_file_enumerate_children(source, "standard::name",
            G_FILE_QUERY_INFO_NOFOLLOW_SYMLINKS, cancel, &e.value));
        e.check();
        g_file_make_directory(dest.get(), cancel, &e.value);
        e.check();
        bool complete = true;
        while (auto child = own(g_file_enumerator_next_file(children.get(), cancel, &e.value))) {
            auto path = own(g_file_enumerator_get_child(children.get(), child.get()));
            if (!transfer(path.get(), dest.get(), g_file_info_get_name(child.get()), move, depth + 1))
                complete = false;
        }
        e.check();
        g_file_enumerator_close(children.get(), cancel, &e.value);
        e.check();
        if (g_file_info_has_attribute(meta.get(), "unix::mode") && g_file_is_native(dest.get())) {
            auto mode = g_file_info_get_attribute_uint32(meta.get(), "unix::mode") & 0777;
            g_file_set_attribute_uint32(dest.get(), "unix::mode", mode,
                                        G_FILE_QUERY_INFO_NOFOLLOW_SYMLINKS, cancel, &e.value);
            if (!e.is(G_IO_ERROR_NOT_SUPPORTED))
                e.check();
        }
        if (move && complete) {
            // Only remove an empty directory. Concurrent additions must survive.
            Error removal;
            g_file_delete(source, cancel, &removal.value);
            removal.check();
        }
        return complete;
    }
    void properties(GFile *source, Report &report) {
        auto details = info(source, "standard::display-name,standard::type,standard::size,"
                                   "standard::content-type,standard::symlink-target,time::modified,"
                                   "owner::user,access::can-write,trash::orig-path");
        auto file = details.get();
        auto &rows = report.properties;
        auto display = g_file_info_get_display_name(file);
        rows.emplace_back("Name", display ? string(display) : label(source));
        if (auto type = g_file_info_get_content_type(file))
            rows.emplace_back("Kind", takeString(g_content_type_get_description(type)));
        if (g_file_info_get_file_type(file) == G_FILE_TYPE_REGULAR)
            rows.emplace_back("Size", takeString(g_format_size_full(g_file_info_get_size(file),
                                                                     G_FORMAT_SIZE_LONG_FORMAT)));
        if (auto parent = own(g_file_get_parent(source)))
            rows.emplace_back("Location", location(parent.get()));
        if (auto link = g_file_info_get_attribute_byte_string(file, "standard::symlink-target"))
            rows.emplace_back("Link target", takeString(g_filename_display_name(link)));
        if (auto origin = g_file_info_get_attribute_byte_string(file, "trash::orig-path"))
            rows.emplace_back("Original path", takeString(g_filename_display_name(origin)));
        if (auto date = g_file_info_get_modification_date_time(file)) {
            rows.emplace_back("Modified", takeString(g_date_time_format(date, "%e %B %Y, %H:%M")));
            g_date_time_unref(date);
        }
        if (auto owner = g_file_info_get_attribute_string(file, "owner::user"))
            rows.emplace_back("Owner", owner);
        if (g_file_info_has_attribute(file, "access::can-write"))
            rows.emplace_back("Access", g_file_info_get_attribute_boolean(file, "access::can-write")
                                           ? "Writable" : "Read only");
    }
    bool single(const Job &job, GFile *source) {
        Error e;
        switch (job.action) {
        case Action::NewFolder: {
            validName(job.destination);
            auto child = own(g_file_get_child_for_display_name(source, job.destination.c_str(), &e.value));
            e.check();
            g_file_make_directory(child.get(), cancel, &e.value);
            break;
        }
        case Action::Rename: {
            validName(job.destination);
            auto renamed = own(g_file_set_display_name(source, job.destination.c_str(), cancel, &e.value));
            break;
        }
        case Action::Trash:
            g_file_trash(source, cancel, &e.value);
            break;
        case Action::Restore: {
            if (!g_file_has_uri_scheme(source, "trash"))
                throw std::runtime_error("Only items in Trash can be restored.");
            auto meta = info(source, "trash::orig-path");
            auto path = g_file_info_get_attribute_byte_string(meta.get(), "trash::orig-path");
            if (!path || !g_path_is_absolute(path))
                throw std::runtime_error("This item has no original location.");
            auto original = own(g_file_new_for_path(path));
            auto parent = own(g_file_get_parent(original.get()));
            if (!parent || !exists(parent.get()))
                throw std::runtime_error("The original folder is missing. Choose a destination with Cut and Paste.");
            return transfer(source, parent.get(), base(original.get()), true);
        }
        case Action::Copy:
        case Action::Move: {
            auto parent = uri(job.destination);
            if (g_file_has_uri_scheme(parent.get(), "trash") || g_file_has_uri_scheme(parent.get(), "recent"))
                throw std::runtime_error("Choose a writable folder for the destination.");
            return transfer(source, parent.get(), base(source), job.action == Action::Move);
        }
        default:
            throw std::logic_error("Unexpected action");
        }
        e.check();
        return true;
    }
public:
    Operations(GCancellable *cancel, Resolve resolve = {}, Progress progress = {})
        : cancel(cancel), resolve(std::move(resolve)), progress(std::move(progress)) {}

    void run(const Job &job, Report &report) {
        for (const auto &path : job.sources) {
            checkpoint();
            auto source = uri(path);
            current = label(source.get());
            bytes(0, 0, this);
            if (job.action == Action::Properties)
                properties(source.get(), report);
            else if (!single(job, source.get())) {
                ++report.skipped;
                continue;
            }
            ++report.done;
        }
    }
};
} // namespace fileops
