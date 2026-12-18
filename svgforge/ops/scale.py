"""`svgforge scale`: resize the canvas, keeping the viewBox correct.

The viewBox holds the original coordinate space, so content scales to
the new root width/height. If the document already has a viewBox it is
left untouched; if not, one is added from the current size.
"""

from __future__ import annotations

import argparse

from .. import core
from ..errors import SvgForgeError


def run(args: argparse.Namespace) -> None:
    if args.factor is not None and (
        args.width is not None or args.height is not None
    ):
        raise SvgForgeError("use either --factor or --width/--height, not both")
    if args.factor is None and args.width is None and args.height is None:
        raise SvgForgeError("scale needs --factor or --width/--height")
    if args.factor is not None and args.factor <= 0:
        raise SvgForgeError("--factor must be positive")
    core.check_separate(args.input, args.output)
    root = core.load_document(args.input)
    width, height = core.root_size(root)
    if args.factor is not None:
        new_width, new_height = width * args.factor, height * args.factor
    elif args.width is not None and args.height is not None:
        new_width, new_height = args.width, args.height
    elif args.width is not None:
        new_width = args.width
        new_height = height * (args.width / width)
    else:
        new_height = args.height
        new_width = width * (args.height / height)
    root.set("width", core.fmt_num(new_width))
    root.set("height", core.fmt_num(new_height))
    if root.get("viewBox") is None:
        root.set(
            "viewBox",
            f"0 0 {core.fmt_num(width)} {core.fmt_num(height)}",
        )
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
