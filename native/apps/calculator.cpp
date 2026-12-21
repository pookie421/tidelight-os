#include "ui.hpp"
#include "math.hpp"
int main() {
    init("Calculator", "calculator", 378, 510);
    styled(window, "calculator");
    gtk_container_set_border_width(GTK_CONTAINER(body), 16);
    gtk_box_set_spacing(GTK_BOX(body), 10);
    W display = styled(entry(body, "0", false), "readout");
    gtk_entry_set_alignment(GTK_ENTRY(display), 1);
    gtk_entry_set_max_length(GTK_ENTRY(display), 256);
    W science = add(body, gtk_grid_new()), grid = styled(add(body, gtk_grid_new(), true), "keypad");
    gtk_widget_set_no_show_all(science, true);
    for (W w : {science, grid}) {
        gtk_grid_set_row_spacing(GTK_GRID(w), 7);
        gtk_grid_set_column_spacing(GTK_GRID(w), 7);
        gtk_grid_set_column_homogeneous(GTK_GRID(w), true);
    }
    gtk_grid_set_column_homogeneous(GTK_GRID(grid), true);
    gtk_grid_set_row_homogeneous(GTK_GRID(grid), true);
    W conversion = overflow(trailing, "Unit conversion", "accessories-calculator-symbolic");
    add(conversion, styled(gtk_label_new("Convert units"), "section-title"));
    vector<string> labels;
    for (auto u : calc::units)
        labels.push_back(u.name);
    W from = combo(conversion, labels), to = combo(conversion, labels);
    W ledger = overflow(trailing, "History", "document-open-recent-symbolic");
    W history = gtk_list_box_new();
    W panel = add(ledger, scroll(history));
    gtk_widget_set_size_request(panel, 280, 200);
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
    button(ledger, "Clear history", [=] {
        gtk_container_foreach(
            GTK_CONTAINER(history), +[](W w, gpointer) { gtk_widget_destroy(w); }, nullptr);
    });
    on(display, "activate", [=] { evaluate(false); });
    auto advanced = add(tools, styled(gtk_toggle_button_new_with_label("ƒx"), "flat"));
    describe(advanced, "Scientific mode");
    on(advanced, "toggled",
       [=] { reveal(science, gtk_toggle_button_get_active(GTK_TOGGLE_BUTTON(advanced))); });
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
    int j = 0;
    for (string key : {"sin(", "cos(", "tan(", "ln(", "log(", "sqrt(", "π", "^"}) {
        W w = gtk_button_new_with_label(key.c_str());
        on(w, "clicked", [=] { press(key); });
        gtk_grid_attach(GTK_GRID(science), w, j % 4, j / 4, 1, 1);
        ++j;
    }
    int i = 0;
    for (string key : {"C", "(", ")", "⌫", "7", "8", "9", "÷", "4", "5", "6",
                       "×", "1", "2", "3", "−", "0", ".", "%", "+", "="}) {
        W w = gtk_button_new_with_label(key.c_str());
        on(w, "clicked", [=] { press(key); });
        if (key == "=")
            styled(w, "suggested-action");
        else if (i % 4 == 3 || i < 4)
            styled(w, "operation");
        gtk_grid_attach(GTK_GRID(grid), w, i % 4, i / 4, key == "=" ? 4 : 1, 1);
        ++i;
    }
    bindKey("Escape", [=] { set(display, ""); });
    gtk_widget_grab_focus(display);
    gtk_widget_set_tooltip_text(advanced, "Scientific functions use radians");
    command("Edit", "Clear", [=] { set(display, ""); }, "Escape");
    command("Edit", "Copy result", [=] {
        gtk_clipboard_set_text(gtk_clipboard_get(GDK_SELECTION_CLIPBOARD), text(display).c_str(), -1);
    });
    command("View", "Toggle scientific mode", [=] { gtk_button_clicked(GTK_BUTTON(advanced)); });
    return run();
}
