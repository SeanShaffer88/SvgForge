"""`svgforge circle`: append a circle to a document."""

from __future__ import annotations

import argparse

from .. import core


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.input, args.output, allow_new_spec=True)
    root = core.load_input(args.input)
    spec: dict = {
        "type": "circle",
        "cx": args.cx,
        "cy": args.cy,
        "r": args.r,
        "fill": args.fill,
    }
    if args.stroke is not None:
        spec["stroke"] = args.stroke
    if args.stroke_width is not None:
        spec["stroke-width"] = args.stroke_width
    root.append(core.make_element(spec, core.root_ns(root)))
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
