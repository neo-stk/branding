"""What the make_logo.py scripts of NeoPBX, NeoStack and NeoStack ID share: the family's colours
and how a file is written.
"""
import os

COLORS = {
    "dark": {"a": "#58a6ff", "m": "#3fd0c4", "b": "#a3e635", "text": "#e4e7e7"},
    "light": {"a": "#1f6feb", "m": "#0f9e96", "b": "#4d8f06", "text": "#1b1e1f"},
}
TILE = "#141616"


def num(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def write(out_dir, name, svg):
    with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg + "\n")
