#include "../apps/file_operations.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

using namespace fileops;
namespace fs = std::filesystem;
static string asUri(const fs::path &path) {
    return takeString(g_filename_to_uri(fs::absolute(path).c_str(), nullptr, nullptr));
}
static string data(const fs::path &path) {
    std::ifstream stream(path);
    return string(std::istreambuf_iterator<char>(stream), {});
}
template <class F> void fails(F f) {
    try { f(); } catch (const std::exception &) { return; }
    assert(false && "Expected an error");
}
static void test(const fs::path &root, const fs::path &external, bool trash) {
    auto cancel = own(g_cancellable_new());
    auto src = root/"source", dest = root/"destination";
    fs::create_directories(src/"Nested"/"deep");
    fs::create_directory(dest);
    std::ofstream(src/"Nested"/"deep"/"leaf") << "Hello";
    std::ofstream(src/"Résumé.txt") << "first";
    fs::create_symlink(src/"Résumé.txt", src/"Nested"/"link");
    fs::create_symlink(src/"Nested"/"deep", root/"alias");
    fs::create_symlink(root/"absent", src/"broken");
    Conflict policy = Conflict::KeepBoth;
    Operations ops(cancel.get(), [&](auto) { return policy; });
    auto apply = [&](Action action, const fs::path &p, string target = "") {
        Report report;
        ops.run({action, {asUri(p)}, target}, report);
        return report;
    };
    for (auto invalid : {".", "..", "", "../escape", "/etc", "x/y"})
        fails([&] { apply(Action::NewFolder, src, invalid); });
    apply(Action::NewFolder, dest, "Folder");
    fails([&] { apply(Action::NewFolder, dest, "Folder"); });
    apply(Action::Rename, dest/"Folder", "New");
    assert(fs::is_directory(dest/"New"));
    apply(Action::Copy, src/"Nested", asUri(dest));
    assert(data(dest/"Nested"/"deep"/"leaf") == "Hello");
    assert(fs::is_symlink(dest/"Nested"/"link"));
    apply(Action::Copy, src/"broken", asUri(dest));
    assert(fs::is_symlink(dest/"broken"));
    fails([&] { apply(Action::Copy, src/"Nested", asUri(root/"alias")); });
    fails([&] { apply(Action::Move, src/"Nested", asUri(src/"Nested")); });
    assert(apply(Action::Move, src/"Nested", asUri(src)).skipped == 1);
    apply(Action::Copy, src/"Résumé.txt", asUri(dest));
    std::ofstream(src/"Résumé.txt") << "second";
    policy = Conflict::Skip;
    assert(apply(Action::Move, src/"Résumé.txt", asUri(dest)).skipped == 1);
    assert(data(dest/"Résumé.txt") == "first" && data(src/"Résumé.txt") == "second");
    policy = Conflict::Cancel;
    try {
        apply(Action::Move, src/"Résumé.txt", asUri(dest));
        assert(false);
    } catch (const Cancelled &) {}
    assert(data(dest/"Résumé.txt") == "first" && data(src/"Résumé.txt") == "second");
    policy = Conflict::KeepBoth;
    apply(Action::Copy, src/"Résumé.txt", asUri(dest));
    apply(Action::Move, src/"Résumé.txt", asUri(dest));
    assert(data(dest/"Résumé (copy).txt") == "second" && data(dest/"Résumé (copy 2).txt") == "second");
    assert(!fs::exists(src/"Résumé.txt") && data(dest/"Résumé.txt") == "first");
    fails([&] { apply(Action::Rename, dest/"Résumé.txt", "Résumé (copy).txt"); });
    assert(data(dest/"Résumé (copy).txt") == "second");
    assert(apply(Action::Properties, dest/"Résumé.txt").properties.size() >= 4);
    fails([&] { apply(Action::Restore, dest/"Résumé.txt"); });
    std::ofstream(src/"interrupted") << string(4 * 1024 * 1024, 'a');
    Operations abort(cancel.get(), {}, [&](auto, goffset bytes, goffset) {
        if (bytes > 0) g_cancellable_cancel(cancel.get());
    });
    try {
        Report report;
        abort.run({Action::Copy, {asUri(src/"interrupted")}, asUri(dest)}, report);
        assert(false);
    } catch (const Cancelled &) {}
    assert(!fs::exists(dest/"interrupted") && fs::exists(src/"interrupted"));
    for (auto &entry : fs::directory_iterator(dest))
        assert(entry.path().filename().string().find(".tidelight-") != 0);
    g_cancellable_reset(cancel.get());
    std::cout << "Names, nested folders, symlinks, conflicts, move, properties and cancellation passed.\n";
    if (!external.empty()) {
        fs::remove(src/"Nested"/"link");
        auto disk = external / ("tidelight-" + takeString(g_uuid_string_random()));
        assert(fs::create_directory(disk));
        try {
            Report report;
            abort.run({Action::Move, {asUri(src/"interrupted")}, asUri(disk)}, report);
            assert(false);
        } catch (const Cancelled &) {}
        assert(fs::is_empty(disk) && fs::file_size(src/"interrupted") == 4 * 1024 * 1024);
        g_cancellable_reset(cancel.get());
        apply(Action::Move, src/"Nested", asUri(disk));
        assert(!fs::exists(src/"Nested") && data(disk/"Nested"/"deep"/"leaf") == "Hello");
        apply(Action::Move, disk/"Nested", asUri(src));
        assert(data(src/"Nested"/"deep"/"leaf") == "Hello");
        assert(fs::remove(disk));
        std::cout << "Moved a directory to a second volume and back.\n";
    }
    if (trash) {
        auto path = dest/"Résumé.txt";
        apply(Action::Trash, path);
        assert(!fs::exists(path));
        std::ofstream(path) << "replacement";
        auto bin = uri("trash:///");
        Error e;
        auto items = own(g_file_enumerate_children(bin.get(), "standard::name,trash::orig-path",
            G_FILE_QUERY_INFO_NOFOLLOW_SYMLINKS, nullptr, &e.value));
        e.check();
        bool restored = false;
        while (auto item = own(g_file_enumerator_next_file(items.get(), nullptr, &e.value))) {
            auto original = g_file_info_get_attribute_byte_string(item.get(), "trash::orig-path");
            if (!original || path != original)
                continue;
            auto f = own(g_file_enumerator_get_child(items.get(), item.get()));
            Report report;
            ops.run({Action::Restore, {takeString(g_file_get_uri(f.get()))}, ""}, report);
            restored = true;
            break;
        }
        e.check();
        assert(restored && data(path) == "replacement" && data(dest/"Résumé (copy 3).txt") == "first");
        std::cout << "Trash and restore with an existing original name passed.\n";
    }
}

int main(int argc, char **argv) {
    auto root = fs::path(takeString(g_dir_make_tmp("tidelight-files-XXXXXX", nullptr)));
    assert(!root.empty());
    try {
        test(root, argc > 1 ? argv[1] : "", argc > 2 && string(argv[2]) == "--trash");
        fs::remove_all(root);
    } catch (const std::exception &error) {
        std::cerr << error.what() << "\nTest directory " << root << "\n";
        return 1;
    }
}
