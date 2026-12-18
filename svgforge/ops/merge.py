"""`svgforge merge`: nest one SVG's content into another as a group."""

from __future__ import annotations

import argparse
import copy
import xml.etree.ElementTree as ET

from .. import core


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.base, args.output)
    core.check_separate(args.over, args.output)
    base = core.load_document(args.base)
    over = core.load_document(args.over)
    group = ET.Element(core.tag(core.root_ns(base), "g"))
    if args.x or args.y:
        group.set(
            "transform",
            f"translate({core.fmt_num(args.x)} {core.fmt_num(args.y)})",
        )
    for child in list(over):
        group.append(copy.deepcopy(child))
    base.append(group)
    core.save_document(base, args.output)
    if not args.quiet:
        print(args.output)
