"""`svgforge text`: append a text element to a document."""

from __future__ import annotations

import argparse

from .. import core


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.input, args.output, allow_new_spec=True)
    root = core.load_input(args.input)
    spec: dict = {
        "type": "text",
        "x": args.x,
        "y": args.y,
        "text": args.text,
        "size": args.size,
        "fill": args.fill,
    }
    if args.anchor is not None:
        spec["text-anchor"] = args.anchor
    if args.font is not None:
        spec["font"] = args.font
    root.append(core.make_element(spec, core.root_ns(root)))
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
