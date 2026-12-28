"""Native display, PipeWire and NetworkManager controls."""
from copy import deepcopy
import json
import re
from subprocess import TimeoutExpired

from settings_backend import command, display_args, display_profile, network_rows, parse_outputs
from settings_ui import combo, entry
from workspace import button, styled
from gi.repository import GLib, Gtk


def displays(p):
    def render(outputs):
        if not outputs:
            p.note("No connected displays were found.", "warning")
            return
        proposed = deepcopy(outputs)
        for name, output in proposed.items():
            if not output["modes"]:
                p.note(f"{name} has no available display modes.")
                continue
            p.section(name)
            mode = output["mode"] or next(iter(output["modes"]))
            modes = combo([(size, size.replace("x", " × ")) for size in output["modes"]], mode)
            rates = combo([], "")
            p.row("Resolution", modes)
            p.row("Refresh rate", rates)

            def update(w, out=output, field=rates):
                size = w.get_active_id()
                field.remove_all()
                for rate in out["modes"][size]:
                    field.append(rate, rate + " Hz")
                field.set_active_id(out["rate"] if out["rate"] in out["modes"][size] else out["modes"][size][0])
                out["rate"] = field.get_active_id()
                out["mode"] = size

            modes.connect("changed", update)
            update(modes)
            rates.connect("changed", lambda w, out=output: out.update(rate=w.get_active_id()))
            p.choice("Orientation", [("normal", "Landscape"), ("left", "Rotate left"),
                                     ("right", "Rotate right"), ("inverted", "Upside down")],
                     output["rotation"], lambda value, out=output: out.update(rotation=value))
            if len(outputs) > 1:
                output["enabled"] = bool(outputs[name]["mode"])
                p.toggle("Use display", output["enabled"], lambda v, out=output: out.update(enabled=v))
                for axis, title in (("x", "Left position"), ("y", "Top position")):
                    field = Gtk.SpinButton.new_with_range(0, 32767, 1)
                    field.set_value(output[axis])
                    field.connect("value-changed", lambda w, a=axis, out=output:
                                  out.update({a: w.get_value_as_int()}))
                    p.row(title + " (pixels)", field)
        p.section("Arrangement")
        if len(outputs) > 1:
            main = next((n for n, out in outputs.items() if out["primary"]), next(iter(outputs)))
            primary = p.row("Primary display", combo([(n, n) for n in outputs], main))
            p.note("Use matching positions to mirror, or place displays side by side using their pixel widths.")
        scale = p.row("Interface scale", combo([(1, "100%"), (2, "200%")],
                                              p.prefs.get("xsettings", "/Gdk/WindowScalingFactor", 1)))

        def apply():
            changes = deepcopy(proposed)
            if len(outputs) > 1:
                for name, out in changes.items():
                    if not out.get("enabled", True):
                        out["mode"] = None
                    out["primary"] = name == primary.get_active_id()
                    if out["primary"] and not out["mode"]:
                        raise ValueError("Select an enabled primary display.")
            preview_layout(p, outputs, changes, int(scale.get_active_id()))

        p.group.add(styled(button("Apply display changes", lambda: p.apply(apply), primary=True), "display-apply"))
        p.note("The previous layout returns after 15 seconds unless you confirm the change.", "warning")

    p.background(lambda: parse_outputs(command("xrandr", "--query")), render)


def preview_layout(p, original, proposed, scale):
    before = display_args(original)
    after = display_args(proposed)
    if parse_outputs(command("xrandr", "--query")) != original:
        raise ValueError("Displays changed. Refresh and try again.")
    old_scale = p.prefs.get("xsettings", "/Gdk/WindowScalingFactor", 1)
    confirmed = False
    try:
        command(*after)
        if scale != old_scale:
            p.prefs.set("xsettings", "/Gdk/WindowScalingFactor", scale)
        dialog = Gtk.MessageDialog(transient_for=p.window, modal=True, text="Keep these display settings?",
                                   message_type=Gtk.MessageType.QUESTION)
        dialog.add_buttons("Revert", Gtk.ResponseType.CANCEL, "Keep changes", Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        remaining = 15

        def countdown():
            nonlocal remaining
            dialog.format_secondary_text(f"Reverting in {remaining} seconds.")
            if remaining <= 0:
                dialog.response(Gtk.ResponseType.CANCEL)
            remaining -= 1
            return True

        countdown()
        timer = GLib.timeout_add(1000, countdown)
        response = dialog.run()
        GLib.source_remove(timer)
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            writes = display_profile(proposed)
            if scale != old_scale:
                writes.extend([("xfwm4", "/general/theme", "Tidelight-HiDPI" if scale == 2 else "Tidelight"),
                               ("xfwm4", "/general/margin_top", 58 * scale),
                               ("xsettings", "/Gtk/CursorThemeSize", 24 * scale)])
            p.prefs.change(writes)
            confirmed = True
    finally:
        if not confirmed:
            if scale != old_scale:
                p.prefs.set("xsettings", "/Gdk/WindowScalingFactor", old_scale)
            command(*before)
    p.window.reload_page()


def audio_state():
    devices = {"Sink": [], "Source": []}
    for node in json.loads(command("pw-dump")):
        if node["type"] != "PipeWire:Interface:Node":
            continue
        props = node["info"]["props"]
        category = props.get("media.class", "").removeprefix("Audio/")
        if category in devices:
            devices[category].append((str(node["id"]), props.get("node.description") or props["node.name"]))
    state = []
    for category, choices in devices.items():
        if not choices:
            continue
        target = f"@DEFAULT_AUDIO_{category.upper()}@"
        info = command("wpctl", "inspect", target)
        selected = re.search(r"^id (\d+)", info)
        volume = command("wpctl", "get-volume", target)
        state.append((category, choices, selected[1] if selected else "", target,
                      float(volume.split()[1]), "MUTED" in volume))
    return state


def sound(p):
    def render(state):
        for category, choices, selected, target, volume, muted in state:
            output = category == "Sink"
            p.section("Output" if output else "Input")
            p.choice("Speakers" if output else "Microphone", choices, selected,
                     lambda value: p.background(lambda: command("wpctl", "set-default", value)))
            p.toggle("Mute", muted, lambda v, t=target: p.background(
                lambda: command("wpctl", "set-mute", t, str(int(v)))))
            slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
            slider.set_size_request(200, -1)
            slider.set_value(volume * 100)
            slider.connect("format-value", lambda _, v: f"{v:.0f}%")
            slider.connect("value-changed", set_volume, target)
            p.row("Volume", slider)
        if not any(row[0] == "Source" for row in state):
            p.note("No microphone detected. Connect a device and refresh.", "warning")
        p.section("Feedback")
        p.switch("Play system sounds", "xsettings", "/Net/EnableEventSounds")
        p.switch("Play input sounds", "xsettings", "/Net/EnableInputFeedbackSounds")

    def set_volume(widget, target):
        def commit():
            widget.timer = None
            value = f"{widget.get_value():.0f}%"
            p.background(lambda: command("wpctl", "set-volume", target, value), lambda _: None, False)
            return False
        if getattr(widget, "timer", None):
            GLib.source_remove(widget.timer)
        widget.timer = GLib.timeout_add(200, commit)

    p.background(audio_state, render)


def nm(*args, **kwargs):
    return command("nmcli", "--colors", "no", "--wait", "25", *args, timeout=30, **kwargs)


def network_state():
    devices = list(network_rows(nm("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status")))
    profiles = [row for row in network_rows(nm("-t", "-f", "UUID,NAME,TYPE,AUTOCONNECT",
                                                "connection", "show")) if row[2] != "loopback"]
    enabled = nm("radio", "wifi") == "enabled"
    nearby = []
    if enabled and any(device[1] == "wifi" for device in devices):
        nearby = list(network_rows(nm("-t", "-f", "SSID,SECURITY,SIGNAL", "device", "wifi", "list",
                                      "--rescan", "no")))
    return devices, profiles, enabled, nearby


def network(p):
    def render(state):
        devices, profiles, enabled, nearby = state
        p.section("Connections")
        p.toggle("Wi-Fi", enabled, lambda v: p.background(lambda: nm("radio", "wifi", "on" if v else "off")))
        for dev, kind, status, connection in devices:
            if kind == "loopback":
                continue
            operation = "disconnect" if status == "connected" else "connect"
            p.action(connection or dev, operation.title(),
                     lambda d=dev, op=operation: p.background(lambda: nm("device", op, d)),
                     f"{dev}  ·  {kind}  ·  {status}")
        if not any(d[1] != "loopback" for d in devices):
            p.note("No network adapter detected. Refresh after connecting a device.", "warning")
        if any(d[1] == "wifi" for d in devices):
            p.section("Nearby networks")
            p.action("Find networks", "Scan", lambda: p.background(
                lambda: nm("device", "wifi", "list", "--rescan", "yes")))
            seen = set()
            for ssid, security, strength in nearby:
                if ssid and ssid not in seen:
                    seen.add(ssid)
                    p.action(ssid, "Join…", lambda s=ssid, sec=security: join(s, sec),
                             f"{security or 'Open'}  ·  {strength}%")
        if profiles:
            p.section("Saved networks")
        for uuid, name, kind, auto in profiles:
            actions = Gtk.Box(spacing=5)
            actions.add(button("Connect", lambda u=uuid: p.background(lambda: nm("connection", "up", "uuid", u))))
            actions.add(button("Edit…", lambda u=uuid, n=name, a=auto: edit(u, n, a)))
            actions.add(button("Forget network", lambda u=uuid, n=name: forget(u, n), "edit-delete"))
            p.row(name, actions, kind)

    def forget(uuid, name):
        if p.form("Forget network?", [], "Forget", f"Remove the saved connection for {name}?",
                  destructive=True) is not None:
            p.background(lambda: nm("connection", "delete", "uuid", uuid))

    def join(ssid, security):
        password = entry()
        password.set_visibility(False)
        fields = [("Password", password)] if security and security != "--" else []
        answer = p.form("Join Wi-Fi", fields, "Join", ssid)
        if answer is not None:
            # Send the secret through stdin, never a process argument or log.
            def connect():
                try:
                    nm("--ask", "device", "wifi", "connect", ssid, stdin=(answer[0] if answer else "") + "\n")
                except (ValueError, TimeoutExpired):
                    raise ValueError("Could not join the network. Check the password and signal.") from None
            p.background(connect)

    def edit(uuid, name, auto):
        def show(data):
            method, addresses, gateway, dns = data
            methods = [(k, v) for k, v in (("auto", "Automatic (DHCP)"), ("manual", "Manual"),
                                            ("disabled", "Disabled"), ("link-local", "Link-local"),
                                            ("shared", "Shared"))]
            values = p.form("Edit network", [("Name", entry(name)),
                            ("Connect automatically", combo([("yes", "Yes"), ("no", "No")], auto)),
                            ("IPv4", combo(methods, method)), ("Addresses with prefix", entry(addresses)),
                            ("Gateway", entry(gateway)), ("DNS servers", entry(dns))],
                            detail="Reconnect to use the new settings.")
            if values:
                title, automatic, mode, address, route, servers = values
                if not title.strip() or not mode or automatic is None:
                    raise ValueError("Choose a connection name, automatic connection option and IPv4 method.")
                changes = ["connection.id", title, "connection.autoconnect", automatic]
                if (mode, address, route, servers) != (method, addresses, gateway, dns):
                    if method == "manual" and mode != method:
                        address, route = "", ""
                    changes.extend(["ipv4.method", mode, "ipv4.addresses", address,
                                    "ipv4.gateway", route, "ipv4.dns", servers])
                p.background(lambda: nm("connection", "modify", "uuid", uuid, *changes))

        def read():
            values = nm("-e", "no", "-g", "ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns",
                        "connection", "show", "uuid", uuid).splitlines()
            return (values + [""] * 4)[:4]

        p.background(read, show)

    p.background(network_state, render)


def color(p):
    p.note("Adjust the software brightness and gamma of each active display for this session.")

    def render(report):
        for block in re.split(r"\n(?=\S)", report):
            line = block.splitlines()[0]
            gamma = re.search(r"Gamma:\s+([0-9.:]+)", block)
            brightness = re.search(r"Brightness:\s+([0-9.]+)", block)
            if " connected " not in line or not gamma or not brightness:
                continue
            name = line.split()[0]
            p.section(name)
            sliders = []
            # RandR reports the inverse of the gamma applied to a channel.
            levels = [float(brightness[1]), *(1 / max(.01, float(v)) for v in gamma[1].split(":"))]
            for title, value in zip(("Brightness", "Red", "Green", "Blue"), levels):
                scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, .25, 1 if not sliders else 2, .01)
                scale.set_value(value)
                scale.set_size_request(200, -1)
                sliders.append(p.row(title, scale))

            def apply(reset=False, output=name, fields=sliders):
                light, *rgb = ["1"] * 4 if reset else [f"{w.get_value():.2f}" for w in fields]
                p.background(lambda: command("xrandr", "--output", output, "--brightness", light,
                                             "--gamma", ":".join(rgb)))
            actions = Gtk.Box(spacing=6)
            actions.add(button("Reset", lambda fn=apply: fn(True)))
            actions.add(button("Apply", apply, primary=True))
            p.row("Color balance", actions)
        if not p.group:
            p.note("No adjustable display found.")

    p.background(lambda: command("xrandr", "--verbose"), render)
