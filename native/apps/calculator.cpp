#include "ui.hpp"
#include "math.hpp"
int main() {
    init("Calculator", "calculator", 440, 520);
    W display = entry(tools, "Expression");
    gtk_entry_set_max_length(GTK_ENTRY(display), 256);
    W science = add(body, box()), grid = add(body, gtk_grid_new(), true);
    gtk_grid_set_column_homogeneous(GTK_GRID(grid), true);
    gtk_grid_set_row_homogeneous(GTK_GRID(grid), true);
    W conversion = add(body, box());
    vector<string> labels;
    for (auto u : calc::units)
        labels.push_back(u.name);
    W from = combo(conversion, labels), to = combo(conversion, labels);
    W history = gtk_list_box_new();
    W panel = add(body, scroll(history));
    gtk_widget_set_size_request(panel, -1, 115);
    auto evaluate = [=](bool convert) {
        try {
            auto input = text(display);
            auto x = calc::Parser{input}.parse();
            if (convert) {
                auto a = calc::units[indexOf(from)], b = calc::units[indexOf(to)];
                x = calc::convert(x, a, b);
                input += " " + string(a.name) + " → " + b.name;
            }
            string result = calc::format(x);
            set(display, result);
            gtk_editable_set_position(GTK_EDITABLE(display), -1);
            say("");
            W row = gtk_button_new_with_label((input + " = " + result).c_str());
            on(row, "clicked", [=] {
                set(display, result);
                gtk_editable_set_position(GTK_EDITABLE(display), -1);
            });
            gtk_list_box_insert(GTK_LIST_BOX(history), row, 0);
            gtk_widget_show_all(history);
        } catch (const std::exception &e) {
            say(e.what());
        }
    };
    button(conversion, "Convert", [=] { evaluate(true); });
    button(conversion, "Clear history", [=] {
        gtk_container_foreach(
            GTK_CONTAINER(history), +[](W w, gpointer) { gtk_widget_destroy(w); }, nullptr);
    });
    on(display, "activate", [=] { evaluate(false); });
    button(tools, "Scientific",
           [=] { gtk_widget_set_visible(science, !gtk_widget_get_visible(science)); });
    auto press = [=](string key) {
        if (key == "=")
            evaluate(false);
        else if (key == "C")
            set(display, "");
        else if (key == "⌫")
            g_signal_emit_by_name(display, "backspace");
        else {
            auto edit = GTK_EDITABLE(display);
            gtk_editable_delete_selection(edit);
            int pos = gtk_editable_get_position(edit);
            gtk_editable_insert_text(edit, key.c_str(), -1, &pos);
            gtk_editable_set_position(edit, pos);
        }
    };
    for (string key : {"sin(", "cos(", "tan(", "ln(", "log(", "sqrt(", "π", "^"})
        button(science, key, [=] { press(key); });
    int i = 0;
    for (string key : {"C", "(", ")", "⌫", "7", "8", "9", "÷", "4", "5", "6",
                       "×", "1", "2", "3", "−", "0", ".", "%", "+", "="}) {
        W w = gtk_button_new_with_label(key.c_str());
        on(w, "clicked", [=] { press(key); });
        gtk_grid_attach(GTK_GRID(grid), w, i % 4, i / 4, key == "=" ? 4 : 1, 1);
        ++i;
    }
    bindKey("Escape", [=] { set(display, ""); });
    gtk_widget_grab_focus(display);
    say("Angles in radians");
    return run();
}
