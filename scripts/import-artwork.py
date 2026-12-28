"""Refresh the selected SVGs and Xfwm masks offline. See THIRD_PARTY.md."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image
from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "overlay/usr/share"
THEME = SHARE / "icons/Tidelight/scalable"
HICOLOR = SHARE / "icons/hicolor/scalable"
COLLOID = "Colloid-icon-theme-ceac6608ecd0e40025cbc2ebbd32bf0e0f4ebc6a"

# Use generic artwork for Tidelight's own apps, including the alternative
# shopping bag and a globe in place of branded store and browser marks.
APPS = {
    "applications": "src/apps/scalable/view-app-grid",
    "calculator": "alternative/apps/scalable/calc",
    "files": "alternative/apps/scalable/file-manager",
    "notes": "alternative/apps/scalable/text-editor",
    "preview": "src/apps/scalable/eog",
    "screenshot": "src/apps/scalable/accessories-screenshot",
    "settings": "alternative/apps/scalable/preferences-system",
    "software": "alternative/apps/scalable/softwarecenter",
    "terminal": "src/apps/scalable/terminal",
    "trash": "src/places/scalable/user-trash",
    "updates": "alternative/apps/scalable/system-software-update",
    "web": "src/categories/32/applications-webapps",
}
PLACES = {
    "folder": "folder", "folder-open": "folder-open", "user-home": "user-home",
    "folder-desktop": "user-desktop", "user-desktop": "user-desktop",
    "folder-download": "folder-download", "folder-documents": "folder-documents",
    "folder-music": "folder-music", "folder-pictures": "folder-images",
    "folder-publicshare": "folder-public", "folder-templates": "folder-templates",
    "folder-videos": "folder-videos", "user-trash": "user-trash",
    "user-trash-full": "user-trash-full", "network-server": "network-server",
}
MIMES = """
application-pdf application-json application-epub+zip application-x-archive
application-x-compressed-tar application-x-tar application-x-gzip application-x-deb
application-x-executable application-x-shellscript application-x-cd-image
application-octet-stream application-x-rar application-x-bzip application-zstd
audio-x-generic font-x-generic image-svg+xml image-webp image-x-generic
package-x-generic text-html text-css text-markdown text-xml text-x-c text-x-cpp
text-x-generic text-x-javascript text-x-python text-x-script video-x-generic
x-office-document x-office-presentation x-office-spreadsheet x-office-calendar
""".split()
ALIASES = {
    "text-plain": "text-x-generic", "text-csv": "x-office-spreadsheet",
    "application-zip": "application-x-archive", "application-gzip": "application-x-gzip",
    "application-vnd.debian.binary-package": "application-x-deb",
    "image-jpeg": "application-image-jpg", "image-png": "image-x-generic",
    "image-gif": "application-image-gif", "application-xml": "text-xml",
    "application-javascript": "text-x-javascript",
}
SHELL = {
    "applications": "apps", "calculator": "calculator", "controls": "toggle_multiple",
    "files": "folder", "network": "wifi_1", "notes": "document_edit",
    "offline": "wifi_off", "preview": "image", "screenshot": "screenshot",
    "search": "search", "settings": "settings", "software": "shopping_bag", "terminal": "window_console",
    "volume": "speaker_2", "web": "globe",
}
STATUS = {"info": "info", "warning": "warning", "success": "checkmark_circle", "error": "dismiss_circle"}
# Standard themed names keep third-party GTK apps and the native tools in sync.
SYMBOLS = {
    "accessories-calculator": "calculator", "applications-graphics": "draw_shape",
    "audio-volume-high": "speaker_2", "audio-volume-medium": "speaker_1",
    "audio-volume-low": "speaker_0", "audio-volume-muted": "speaker_mute",
    "battery": "battery_6", "channel-secure": "lock_closed",
    "document-new": "document_add", "document-open": "folder_open",
    "document-open-recent": "history", "document-print": "print",
    "document-save": "save", "document-save-as": "save_copy",
    "edit-copy": "copy", "edit-cut": "cut", "edit-delete": "delete",
    "edit-find": "search", "edit-paste": "clipboard_paste",
    "edit-redo": "arrow_redo", "edit-select-all": "select_all_on", "edit-undo": "arrow_undo",
    "folder": "folder", "folder-open": "folder_open", "folder-new": "folder_add",
    "folder-documents": "document", "folder-download": "arrow_download",
    "folder-pictures": "image", "folder-music": "music_note_2", "folder-videos": "video",
    "go-next": "arrow_right", "go-previous": "arrow_left",
    "go-down": "chevron_down", "go-up": "chevron_up", "go-home": "home",
    "help-about": "info", "help-browser": "question_circle", "image-x-generic": "image",
    "list-add": "add", "list-remove": "subtract", "multimedia-player": "play_circle",
    "network-wired": "network_check", "network-wireless": "wifi_1",
    "non-starred": "star", "starred": "star", "object-rotate-right": "rotate_right",
    "object-select": "checkmark", "open-menu": "more_horizontal", "process-stop": "dismiss",
    "text-editor": "document_edit", "user-not-tracked": "person_prohibited",
    "view-refresh": "arrow_clockwise", "view-app-grid": "apps", "view-dual": "dual_screen",
    "user-home": "home", "user-trash": "delete", "user-trash-full": "delete",
    "drive-harddisk": "hard_drive", "document-properties": "document_settings",
    "window-close": "dismiss", "window-minimize": "subtract", "window-maximize": "square",
    "window-restore": "square_multiple", "window-new": "window_new", "focus-windows": "window_multiple",
    "zoom-fit-best": "arrow_fit", "zoom-in": "zoom_in", "zoom-out": "zoom_out",
    "system-lock-screen": "lock_closed", "system-shutdown": "power",
    "software-update-available": "arrow_sync_circle",
    "preferences-desktop-appearance": "paint_brush", "user-desktop": "window_header_horizontal",
    "preferences-system": "settings", "video-display": "desktop", "preferences-system-notifications": "alert",
    "input-keyboard": "keyboard", "preferences-desktop-keyboard-shortcuts": "key",
    "input-mouse": "desktop_cursor", "preferences-system-windows": "window",
    "preferences-desktop-multitasking": "window_multiple",
    "preferences-desktop-accessibility": "accessibility", "applications-other": "apps",
    "drive-removable-media": "usb", "preferences-color": "color", "system-log-out": "sign_out",
    "preferences-system-time": "clock", "computer": "laptop", "preferences-other": "options",
}
WINDOWS = {
    "close": "dismiss", "hide": "subtract", "maximize": "square",
    "maximize-toggled": "square_multiple", "menu": "chevron_down",
    "stick": "pin", "stick-toggled": "pin_off", "shade": "chevron_up",
    "shade-toggled": "chevron_down",
}


def archive(path, checksum):
    if sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError(f"Unexpected archive: {path}")
    return tarfile.open(path)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        path.unlink()
    path.write_bytes(data.rstrip() + b"\n")


def colloid(pack):
    def icon(path):
        return pack.extractfile(f"{COLLOID}/{path}.svg").read()

    for name, source in APPS.items():
        write(HICOLOR / f"apps/tidelight-{name}.svg", icon(source))
    for name, source in PLACES.items():
        write(THEME / f"places/{name}.svg", icon(f"src/places/scalable/{source}"))
    for name in [*MIMES, *ALIASES]:
        write(THEME / f"mimetypes/{name}.svg", icon("src/mimetypes/scalable/" + ALIASES.get(name, name)))
    for name in ("drive-harddisk", "drive-removable-media", "drive-optical", "computer", "camera-photo"):
        write(THEME / f"devices/{name}.svg", icon("src/devices/scalable/" + name))


def fluent(pack):
    files = set(pack.getnames())

    def icon(name, size=16, style="regular"):
        for px in dict.fromkeys((size, 20, 24)):
            path = f"package/icons/{name}_{px}_{style}.svg"
            if path in files:
                return pack.extractfile(path).read()
        raise ValueError(name)

    for name, source in SHELL.items():
        # panel-glass swaps literal white to black on light surfaces.
        svg = icon(source, 20, "filled")
        write(SHARE / f"tidelight/symbols/{name}.svg", svg.replace(b"<svg ", b'<svg fill="white" '))
    for name, source in STATUS.items():
        write(HICOLOR / f"status/tidelight-{name}-symbolic.svg", icon(source, 16, "filled"))
    for name, source in SYMBOLS.items():
        # Reserve outlines for empty states, window outlines and unchecked favorites.
        style = "regular" if name in ("non-starred", "user-trash", "window-maximize", "window-restore") else "filled"
        write(THEME / f"actions/{name}-symbolic.svg", icon(source, 16, style))

    # Keep the ordinary build and the byte-for-byte Xfwm checks dependency-free.
    masks = {}
    for action, source in WINDOWS.items():
        svg = icon(source, 16, "filled" if action in ("close", "hide") else "regular")
        if action in ("close", "hide", "maximize"):
            filename = "minimize" if action == "hide" else action
            color = "#bd2842" if action == "close" else "#203653"
            light = svg.replace(b'width="16" height="16" viewBox="0 0 16 16"',
                                f'width="22" height="22" viewBox="-3 -3 22 22" fill="{color}"'.encode())
            write(SHARE / f"themes/Tidelight-Light/gtk-3.0/{filename}.svg", light)
        for scale in (1, 2):
            width = 16 * scale
            png = svg_to_bytes(svg_string=svg.decode(), width=width, height=width, skip_system_fonts=True)
            alpha = Image.open(BytesIO(png)).getchannel("A").tobytes()
            masks[f"{action}@{scale}"] = [alpha[i:i+width].hex() for i in range(0, len(alpha), width)]
    (ROOT / "scripts/fluent-masks.json").write_text(json.dumps(masks, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("colloid", type=Path)
    parser.add_argument("fluent", type=Path)
    args = parser.parse_args()
    with archive(args.colloid, "3f731f9f13b1c1403893561ff92adec7b3ab07c5495f55c78c111b07a10a296e") as pack:
        colloid(pack)
    with archive(args.fluent, "480f00b88a01e901091be5fe3dfa2aeece46d3ad31da68414327a7e6161b0183") as pack:
        fluent(pack)
