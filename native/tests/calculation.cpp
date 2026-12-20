#include "../apps/math.hpp"
#include <cassert>
#include <iostream>
int main() {
    using namespace calc;
    for (auto [input, answer] : {std::pair{"0.1+0.2", "0.3"},
                                 {"−3×(8−2)÷2", "-9"},
                                 {"1+2*3", "7"},
                                 {"50% + .25", "0.75"},
                                 {"2^3^2", "512"},
                                 {"-2^2", "-4"},
                                 {"2^-2", "0.25"},
                                 {"sin(pi/2)+sqrt(9)", "4"},
                                 {"1e-3", "0.001"},
                                 {"log(100)", "2"}}) {
        auto actual = format(Parser{input}.parse());
        if (actual != answer) {
            std::cerr << input << " produced " << actual << "\n";
            return 1;
        }
    }
    for (auto invalid : {"",         "1/0",      "1 2",   "3+",     "(4",      "5**6", "abc",
                         "sqrt(-1)", "log(0)",   "2..3",  "2e",     "2e-",     "()",   "4%%",
                         "1e99999",  "2^999999", "1/0+1", "1/(-0)", "sin(1)2", "3)",   "."}) {
        try {
            Parser{invalid}.parse();
            std::cerr << "accepted " << invalid << "\n";
            return 1;
        } catch (const std::invalid_argument &) {
        }
    }
    try {
        Parser{std::string(257, '2')}.parse();
        return 1;
    } catch (const std::invalid_argument &) {
    }
    assert(format(convert(32, units[9], units[8])) == "0");
    assert(format(convert(1, units[1], units[0])) == "1000");
    try {
        convert(1, units[1], units[5]);
        return 1;
    } catch (const std::invalid_argument &) {
    }
    std::cout << "Calculator expressions and conversions passed.\n";
}
