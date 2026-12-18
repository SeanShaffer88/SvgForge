"""`svgforge new`: write a blank SVG canvas."""

from __future__ import annotations

import argparse

from .. import core


def run(args: argparse.Namespace) -> None:
    root = core.new_document(args.width, args.height, args.background)
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
