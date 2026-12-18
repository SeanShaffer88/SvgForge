"""Command line entry point. Parsing only; work lives in svgforge.ops."""

from __future__ import annotations

import argparse
import sys

from .errors import SvgForgeError
from .ops import (
    build,
    circle,
    export,
    iconsheet,
    info,
    line,
    merge,
    new,
    path,
    recolor,
    rect,
    scale,
    text,
)


def _number(text: str) -> float | int:
    """Argparse type: '10' -> 10, '2.5' -> 2.5."""
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"bad number: {text!r}") from None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="svgforge",
        description="Small, fast SVG generation and editing engine: "
        "shapes, text, paths, JSON specs, icon sheets.",
    )
    p.add_argument("--quiet", action="store_true", help="less output")
    sub = p.add_subparsers(dest="command", required=True)

    n = sub.add_parser("new", help="write a blank SVG canvas")
    n.add_argument("output")
    n.add_argument("--width", type=_number, required=True)
    n.add_argument("--height", type=_number, required=True)
    n.add_argument("--background", help="background color, e.g. #ffffff")
    n.set_defaults(func=new.run)

    r = sub.add_parser("rect", help="append a rectangle")
    r.add_argument("input", help="SVG file, or -new:W:H for a fresh canvas")
    r.add_argument("output")
    r.add_argument("--x", type=_number, required=True)
    r.add_argument("--y", type=_number, required=True)
    r.add_argument("--width", type=_number, required=True)
    r.add_argument("--height", type=_number, required=True)
    r.add_argument("--fill", required=True)
    r.add_argument("--stroke")
    r.add_argument("--stroke-width", type=_number)
    r.add_argument("--rx", type=_number)
    r.set_defaults(func=rect.run)

    c = sub.add_parser("circle", help="append a circle")
    c.add_argument("input", help="SVG file, or -new:W:H for a fresh canvas")
    c.add_argument("output")
    c.add_argument("--cx", type=_number, required=True)
    c.add_argument("--cy", type=_number, required=True)
    c.add_argument("--r", type=_number, required=True)
    c.add_argument("--fill", required=True)
    c.add_argument("--stroke")
    c.add_argument("--stroke-width", type=_number)
    c.set_defaults(func=circle.run)

    li = sub.add_parser("line", help="append a line")
    li.add_argument("input", help="SVG file, or -new:W:H for a fresh canvas")
    li.add_argument("output")
    li.add_argument("--x1", type=_number, required=True)
    li.add_argument("--y1", type=_number, required=True)
    li.add_argument("--x2", type=_number, required=True)
    li.add_argument("--y2", type=_number, required=True)
    li.add_argument("--stroke", required=True)
    li.add_argument("--stroke-width", type=_number, required=True)
    li.set_defaults(func=line.run)

    t = sub.add_parser("text", help="append a text element")
    t.add_argument("input", help="SVG file, or -new:W:H for a fresh canvas")
    t.add_argument("output")
    t.add_argument("--x", type=_number, required=True)
    t.add_argument("--y", type=_number, required=True)
    t.add_argument("--text", required=True)
    t.add_argument("--size", type=_number, required=True)
    t.add_argument("--fill", required=True)
    t.add_argument("--anchor", choices=["start", "middle", "end"])
    t.add_argument("--font", help="font family, e.g. sans-serif")
    t.set_defaults(func=text.run)

    pa = sub.add_parser("path", help="append a path element")
    pa.add_argument("input", help="SVG file, or -new:W:H for a fresh canvas")
    pa.add_argument("output")
    pa.add_argument("--d", required=True, help='path data, e.g. "M0 0 L10 10 Z"')
    pa.add_argument("--fill")
    pa.add_argument("--stroke")
    pa.add_argument("--stroke-width", type=_number)
    pa.set_defaults(func=path.run)

    b = sub.add_parser("build", help="build a whole SVG from a JSON spec")
    b.add_argument("spec", help="JSON spec file")
    b.add_argument("output")
    b.set_defaults(func=build.run)

    rc = sub.add_parser("recolor", help="replace a color everywhere")
    rc.add_argument("input")
    rc.add_argument("output")
    rc.add_argument("--from", dest="from_color", required=True)
    rc.add_argument("--to", dest="to_color", required=True)
    rc.set_defaults(func=recolor.run)

    s = sub.add_parser("scale", help="resize the canvas, fixing the viewBox")
    s.add_argument("input")
    s.add_argument("output")
    s.add_argument("--factor", type=float)
    s.add_argument("--width", type=_number)
    s.add_argument("--height", type=_number)
    s.set_defaults(func=scale.run)

    m = sub.add_parser("merge", help="nest one SVG into another as a group")
    m.add_argument("base")
    m.add_argument("over")
    m.add_argument("output")
    m.add_argument("--x", type=_number, default=0)
    m.add_argument("--y", type=_number, default=0)
    m.set_defaults(func=merge.run)

    ic = sub.add_parser("iconsheet", help="lay out elements in a grid sheet")
    ic.add_argument("spec", help="JSON file: a list of element lists, one per cell")
    ic.add_argument("output")
    ic.add_argument("--cols", type=int, required=True)
    ic.add_argument("--cell", type=_number, required=True, help="cell size in units")
    ic.set_defaults(func=iconsheet.run)

    e = sub.add_parser("export", help="export to PNG or PDF (needs cairosvg)")
    e.add_argument("input")
    e.add_argument("output")
    e.add_argument("--format", choices=["png", "pdf"], required=True)
    e.set_defaults(func=export.run)

    inf = sub.add_parser("info", help="print size and element counts as JSON")
    inf.add_argument("input")
    inf.set_defaults(func=info.run)

    return p


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    # Argparse would treat the '-new:W:H' fresh-canvas input as a flag;
    # shield it to 'new:W:H' (core accepts both spellings).
    argv = [
        f"new:{arg[5:]}" if arg.startswith("-new:") else arg for arg in argv
    ]
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except SvgForgeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
