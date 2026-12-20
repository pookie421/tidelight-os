#pragma once
#include <cmath>
#include <cctype>
#include <iomanip>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <string>
namespace calc {
using std::string;
struct Parser {
    string s;
    size_t i = 0;
    [[noreturn]] void error() {
        throw std::invalid_argument("Invalid expression near character " + std::to_string(i + 1));
    }
    char peek() {
        while (i < s.size() && std::isspace((unsigned char)s[i]))
            ++i;
        return s[i];
    }
    bool eat(char c) {
        if (peek() != c)
            return false;
        ++i;
        return true;
    }
    long double checked(long double x) {
        if (!std::isfinite(x))
            error();
        return x;
    }
    long double atom() {
        if (eat('(')) {
            auto x = sum();
            if (!eat(')'))
                error();
            return x;
        }
        if (std::isalpha((unsigned char)peek())) {
            size_t start = i;
            while (std::isalpha((unsigned char)s[i]))
                ++i;
            auto name = s.substr(start, i - start);
            if (name == "pi")
                return std::acos(-1.L);
            if (name == "e")
                return std::exp(1.L);
            if (!eat('('))
                error();
            auto x = sum();
            if (!eat(')'))
                error();
            if (name == "sin")
                return std::sin(x);
            if (name == "cos")
                return std::cos(x);
            if (name == "tan")
                return std::tan(x);
            if (name == "ln")
                return checked(std::log(x));
            if (name == "log")
                return checked(std::log10(x));
            if (name == "sqrt")
                return checked(std::sqrt(x));
            if (name == "abs")
                return std::abs(x);
            error();
        }
        size_t start = i;
        while (std::isdigit((unsigned char)s[i]))
            ++i;
        if (s[i] == '.') {
            ++i;
            while (std::isdigit((unsigned char)s[i]))
                ++i;
        }
        if (s[i] == 'e' || s[i] == 'E') {
            ++i;
            if (s[i] == '+' || s[i] == '-')
                ++i;
            while (std::isdigit((unsigned char)s[i]))
                ++i;
        }
        std::istringstream input(s.substr(start, i - start));
        input.imbue(std::locale::classic());
        long double value;
        if (!(input >> value) || !input.eof())
            error();
        return checked(value);
    }
    long double power() {
        if (eat('-'))
            return -power();
        if (eat('+'))
            return power();
        auto x = atom();
        if (eat('%'))
            x /= 100;
        if (eat('^'))
            x = checked(std::pow(x, power()));
        return x;
    }
    long double product() {
        auto x = power();
        for (;;) {
            if (eat('*'))
                x = checked(x * power());
            else if (eat('/')) {
                auto y = power();
                if (!y)
                    error();
                x = checked(x / y);
            } else
                return x;
        }
    }
    long double sum() {
        auto x = product();
        for (;;) {
            if (eat('+'))
                x = checked(x + product());
            else if (eat('-'))
                x = checked(x - product());
            else
                return x;
        }
    }
    long double parse() {
        if (s.size() > 256)
            error();
        for (auto item : {std::pair{"−", "-"}, {"×", "*"}, {"÷", "/"}, {"π", "pi"}}) {
            for (auto pos = s.find(item.first); pos != string::npos; pos = s.find(item.first))
                s.replace(pos, string(item.first).size(), item.second);
        }
        auto result = sum();
        if (peek() || i != s.size())
            error();
        return result;
    }
};
inline string format(long double x) {
    if (!std::isfinite(x))
        throw std::invalid_argument("Out of range");
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << std::setprecision(16) << (x == 0 ? 0 : x);
    return out.str();
}
struct Unit {
    const char *name;
    int category;
    long double scale, offset = 0;
};
inline const Unit units[] = {
    {"m", 0, 1},       {"km", 0, 1000},        {"mi", 0, 1609.344L},  {"ft", 0, .3048L},
    {"in", 0, .0254L}, {"kg", 1, 1},           {"lb", 1, .45359237L}, {"g", 1, .001L},
    {"°C", 2, 1},      {"°F", 2, 5.L / 9, 32}, {"K", 2, 1, 273.15L}};
inline long double convert(long double x, Unit from, Unit to) {
    if (from.category != to.category)
        throw std::invalid_argument("Choose units of the same type");
    return (x - from.offset) * from.scale / to.scale + to.offset;
}
} // namespace calc
