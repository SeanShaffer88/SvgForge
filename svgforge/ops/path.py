"""`svgforge path`: append a path element to a document."""

from __future__ import annotations

import argparse

from .. import core
from ..errors import SvgForgeError


def run(args: argparse.Namespace) -> None:
    if args.fill is None and args.stroke is None:
        raise SvgForgeError("path needs at least one of --fill or --stroke")
    core.check_separate(args.input, args.output, allow_new_spec=True)
    root = core.load_input(args.input)
    spec: dict = {"type": "path", "d": args.d}
    if args.fill is not None:
        spec["fill"] = args.fill
    if args.stroke is not None:
        spec["stroke"] = args.stroke
    if args.stroke_width is not None:
        spec["stroke-width"] = args.stroke_width
    root.append(core.make_element(spec, core.root_ns(root)))
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
