// Private C ABI for ctypes. The caller owns all buffers for the duration of
// each call. No GTK objects, retained pointers, allocations or worker threads.
#include <stddef.h>
#include <string.h>

using Byte = unsigned char;

extern "C" void tl_bgra(Byte *pixels, size_t bytes) noexcept {
    for (size_t i = 0; i < bytes / 4; ++i) {
        auto *p = pixels + i * 4;
        const auto r = p[0];
        p[0] = p[2];
        p[2] = r;
    }
}

// Sample just the central rows of the strip, ignoring its guard band.
extern "C" int tl_light(const Byte *pixels, size_t bytes, int x, int y,
                        int w, int h, int stride, int was_light) noexcept {
    if (x < 0 || y < 0 || w <= 0 || h <= 0 || stride < w || x > stride - w ||
        size_t(y) + h > bytes / 4 / stride)
        return -1;
    const size_t rows[] = {size_t(h) / 3, size_t(h) / 2, 2 * size_t(h) / 3};
    const size_t step = w < 48 ? 1 : w / 48;
    unsigned total = 0, count = 0;
    for (auto row : rows) {
        const auto *line = pixels + ((row + y) * stride + x) * 4;
        for (size_t i = 0; i < size_t(w); i += step) {
            const auto *p = line + i * 4;
            total += 54 * p[2] + 183 * p[1] + 19 * p[0];
            ++count;
        }
    }
    return total > count * 256 * (was_light ? 120 : 151);
}

// The launcher supplies normalized UTF-8 keys and nonempty query terms.
// 0 = title prefix, 1 = all words in title, 2 = metadata, 3 = no match.
extern "C" void tl_match(const char *const *names, const char *const *keys,
                         size_t count, const char *const *words, size_t terms,
                         const char *phrase, Byte *rank) noexcept {
    const size_t length = strlen(phrase);
    for (size_t i = 0; i < count; ++i) {
        bool title = true;
        size_t j = 0;
        for (; j < terms; ++j) {
            if (!strstr(keys[i], words[j]))
                break;
            if (title && !strstr(names[i], words[j]))
                title = false;
        }
        rank[i] = j != terms ? 3 : strncmp(names[i], phrase, length) == 0 ? 0 : title ? 1 : 2;
    }
}
