"""Check crash recovery without an X server or changes to a user's session."""
from pathlib import Path
import os
import subprocess
import tempfile


source = Path(__file__).resolve().parents[1] / "overlay/usr/lib/tidelight/panel-session"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    supervisor = source.read_text().replace("/usr/lib/tidelight/panel-glass", "mock-panel")
    for name, body in {
        "mock-panel": 'echo "${TIDELIGHT_SOLID:-0}" >> attempts; exit "$PANEL_STATUS"',
        "xset": 'exit "$DISPLAY_STATUS"',
        "sleep": 'echo "$1" >> delays',
    }.items():
        mock = root / name
        mock.write_text("#!/bin/sh\n" + body + "\n")
        mock.chmod(0o755)

    def check(panel, display, exit_code, modes, delays):
        for name in ("attempts", "delays"):
            (root / name).write_text("")
        result = subprocess.run(
            ["sh", "-c", supervisor], cwd=root, timeout=5,
            env={"DISPLAY": ":123", "PATH": tmp + os.pathsep + os.defpath,
                 "PANEL_STATUS": str(panel), "DISPLAY_STATUS": str(display)})
        assert result.returncode == exit_code
        assert (root / "attempts").read_text().split() == modes.split()
        assert (root / "delays").read_text().split() == delays.split()

    check(0, 0, 0, "0", "")
    check(1, 1, 0, "0", "")
    check(1, 0, 1, "0 0 1 1", "1 2 3 4")
    print("Panel shutdown, display loss, bounded restarts and solid fallback passed.")
