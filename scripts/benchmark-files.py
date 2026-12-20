"""Measure Files enumeration, ordering and filtering in a Tidelight session."""
from argparse import ArgumentParser
from pathlib import Path
import random
import runpy
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

parser = ArgumentParser(description=__doc__)
parser.add_argument("--program", default="/usr/bin/tidelight-files")
args = parser.parse_args()
Files = runpy.run_path(args.program, run_name="files")["Files"]
from desktop_ui import DesktopApplication
from gi.repository import Gio, GLib, Gtk

app = DesktopApplication("org.tidelight.FilesBenchmark")
app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
app.register(None)
window = Files(app)
window.show_all()


def load(folder):
    start = perf_counter()
    window.start(str(folder))
    loop = GLib.MainLoop()

    def check():
        if window.status.get_text().startswith("1500 items") or perf_counter() - start > 60:
            loop.quit()
            return False
        return True

    GLib.timeout_add(5, check)
    loop.run()
    elapsed = perf_counter() - start
    if elapsed > 60 or [row[1] for row in window.filtered] != names:
        raise RuntimeError(f"Folder did not finish in order: {window.status.get_text()}")
    return elapsed


with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    names = [f"Document {i:05}.txt" for i in range(1500)]
    order = names.copy()
    random.Random(17).shuffle(order)
    for name in order:
        (folder / name).touch()
    load(folder)
    refresh = [load(folder) for _ in range(5)]
    filtering = []
    for query in ("000", "ment") * 5:
        window.search.set_text(query)
        start = perf_counter()
        window.filter_rows()
        filtering.append(perf_counter() - start)
        assert len(window.filtered) == sum(query in name for name in names)
    window.destroy()
    for label, samples in (("Refresh", refresh), ("Filter", filtering)):
        print(f"{label} median {median(samples)*1000:.1f} ms, samples",
              [round(x*1000, 1) for x in samples])
