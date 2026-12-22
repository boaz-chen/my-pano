"""Render only into a separate checkout's preview directory."""
import json
import shutil
import sys
from pathlib import Path

from generate import ROOT, build


def render_preview(checkout):
    output = checkout / "preview"
    if output.is_symlink() or any(p.is_symlink() for p in output.rglob("*")):
        raise ValueError("Refusing symlinks in preview")
    source = json.loads((checkout / "schedule.json").read_text(encoding="utf-8"))
    build(source, output, preview=True)
    for asset in ("app.js", "style.css", "pano-logo.webp"):
        shutil.copyfile(ROOT / asset, output / asset)


if __name__ == "__main__":
    render_preview(Path(sys.argv[1]))
