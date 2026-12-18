"""`svgforge line`: append a line to a document."""

from __future__ import annotations

import argparse

from .. import core


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.input, args.output, allow_new_spec=True)
    root = core.load_input(args.input)
    spec = {
        "type": "line",
        "x1": args.x1,
        "y1": args.y1,
        "x2": args.x2,
        "y2": args.y2,
        "stroke": args.stroke,
        "stroke-width": args.stroke_width,
    }
    root.append(core.make_element(spec, core.root_ns(root)))
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
