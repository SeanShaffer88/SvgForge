"""`svgforge recolor`: replace a color in fill, stroke, and stop-color."""

from __future__ import annotations

import argparse

from .. import core

_COLOR_ATTRS = ("fill", "stroke", "stop-color")


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.input, args.output)
    root = core.load_document(args.input)
    target = args.from_color.strip().lower()
    for el in root.iter():
        for attr in _COLOR_ATTRS:
            value = el.get(attr)
            if value is not None and value.strip().lower() == target:
                el.set(attr, args.to_color)
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
