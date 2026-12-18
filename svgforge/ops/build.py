"""`svgforge build`: build a whole SVG from a JSON spec."""

from __future__ import annotations

import argparse

from .. import core
from ..errors import SvgForgeError


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.spec, args.output)
    spec = core.load_json(args.spec)
    if not isinstance(spec, dict):
        raise SvgForgeError("build spec must be a JSON object")
    if "width" not in spec or "height" not in spec:
        raise SvgForgeError("build spec needs 'width' and 'height'")
    width = core.as_num(spec["width"], "width")
    height = core.as_num(spec["height"], "height")
    root = core.new_document(width, height, spec.get("background"))
    defs = spec.get("defs")
    if defs:
        root.insert(0, core.make_defs(defs, core.SVG_NS))
    for element_spec in spec.get("elements", []):
        root.append(core.make_element(element_spec, core.SVG_NS))
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
