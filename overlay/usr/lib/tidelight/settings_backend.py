"""Typed desktop preferences and device queries for Tidelight Settings."""
import os
import re
import subprocess

from gi.repository import Gio, GLib


class Preferences:
    """Read one channel at a time and preserve the native type of each key."""

    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.cache = {}

    def call(self, method, signature="()", *args):
        return self.bus.call_sync(
            "org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf", method,
            GLib.Variant(signature, args), None, Gio.DBusCallFlags.NONE, 3000, None)

    def channels(self):
        return sorted(self.call("ListChannels").unpack()[0])

    def channel(self, name):
        if name not in self.cache:
            values = self.call("GetAllProperties", "(ss)", name, "/").get_child_value(0)
            # A variant dictionary is a sequence. Looking up each key again
            # rescans the channel. Unbox each value once, preserving its type.
            channel = {}
            for i in range(values.n_children()):
                entry = values.get_child_value(i)
                channel[entry.get_child_value(0).get_string()] = entry.get_child_value(1).get_variant()
            self.cache[name] = channel
        return self.cache[name]

    def get(self, name, key, fallback=None):
        value = self.channel(name).get(key)
        return value.unpack() if value is not None else fallback

    def set(self, channel, key, value, kind=None):
        if not isinstance(value, GLib.Variant):
            current = self.channel(channel).get(key)
            if current is not None:
                kind = current.get_type_string()
            if not kind:
                kind = {bool: "b", str: "s", int: "i", float: "d"}[type(value)]
            if kind == "av":
                value = [GLib.Variant("s", item) for item in value]
            value = GLib.Variant(kind, value)
        self.call("SetProperty", "(ssv)", channel, key, value)
        self.cache.pop(channel, None)

    def reset(self, channel, key):
        self.call("ResetProperty", "(ssb)", channel, key, False)
        self.cache.pop(channel, None)

    def change(self, writes):
        """Roll back earlier writes if a later property is locked or invalid."""
        previous = []
        try:
            for channel, key, *values in writes:
                old = self.channel(channel).get(key)
                if values:
                    self.set(channel, key, *values)
                else:
                    self.reset(channel, key)
                previous.append((channel, key, old))
        except Exception:
            for channel, key, old in reversed(previous):
                if old is None:
                    self.reset(channel, key)
                else:
                    self.set(channel, key, old)
            raise


def command(*args, stdin=None, timeout=8):
    result = subprocess.run(args, input=stdin, capture_output=True, text=True,
                            env={**os.environ, "LC_ALL": "C.UTF-8"}, timeout=timeout)
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"{args[0]} could not complete the request.")
    return result.stdout.strip()


def parse_outputs(report):
    outputs = {}
    current = None
    for line in report.splitlines():
        if not line.startswith(" "):
            current = None
            match = re.match(r"^(\S+) connected( primary)?(?: \d+x\d+([+-]\d+)([+-]\d+))?(?: (left|right|inverted))?", line)
            if match:
                name, primary, x, y, rotation = match.groups()
                current = dict(name=name, primary=bool(primary), x=int(x or 0), y=int(y or 0),
                               rotation=rotation or "normal", mode=None, rate=None, modes={})
                outputs[name] = current
        elif current:
            fields = line.split()
            if len(fields) < 2 or not re.fullmatch(r"\d+x\d+", fields[0]):
                continue
            for value in fields[1:]:
                rate = value.rstrip("*+")
                if not re.fullmatch(r"\d+(?:\.\d+)?", rate):
                    continue
                current["modes"].setdefault(fields[0], []).append(rate)
                if "*" in value:
                    current.update(mode=fields[0], rate=rate)
    return outputs


def display_args(outputs):
    args = ["xrandr"]
    if not any(out["mode"] for out in outputs.values()):
        raise ValueError("Leave at least one display enabled.")
    if not any(out["mode"] and out["primary"] for out in outputs.values()):
        args.append("--noprimary")
    for name, out in outputs.items():
        args.extend(["--output", name])
        if not out["mode"]:
            args.append("--off")
            continue
        if out["rate"] not in out["modes"].get(out["mode"], []):
            raise ValueError("This display no longer offers that mode. Refresh the list.")
        args.extend(["--mode", out["mode"], "--rate", out["rate"], "--rotate", out["rotation"],
                     "--pos", f'{out["x"]}x{out["y"]}'])
        if out["primary"]:
            args.append("--primary")
    return args


def display_profile(outputs):
    writes = []
    for name, out in outputs.items():
        base = "/Default/" + name
        writes.extend([("displays", base, name), ("displays", base + "/Active", bool(out["mode"]))])
        if out["mode"]:
            degrees = {"normal": 0, "left": 90, "inverted": 180, "right": 270}
            for key, value in (("Resolution", out["mode"]), ("RefreshRate", float(out["rate"])),
                               ("Primary", out["primary"]), ("Position/X", out["x"]),
                               ("Position/Y", out["y"]), ("Rotation", degrees[out["rotation"]]),
                               ("Reflection", "0"), ("Scale", 1.0)):
                writes.append(("displays", base + "/" + key, value))
    return writes


def network_rows(output):
    # nmcli -t escapes colons and backslashes, including those inside SSIDs.
    for line in output.splitlines():
        fields = [""]
        escaped = False
        for char in line:
            if escaped:
                fields[-1] += char
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == ":":
                fields.append("")
            else:
                fields[-1] += char
        yield fields
