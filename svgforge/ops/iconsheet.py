"""`svgforge iconsheet`: lay out per-cell element lists in a grid sheet.

The spec is a JSON list with one element list per cell:
[[{...element...}, ...], [{...}], ...]. A JSON object with a 'cells'
list (and optional 'background') is also accepted.
"""

from __future__ import annotations

import argparse
import math
import xml.etree.ElementTree as ET

from .. import core
from ..errors import SvgForgeError


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.spec, args.output)
    spec = core.load_json(args.spec)
    background = None
    if isinstance(spec, dict):
        cells = spec.get("cells")
        background = spec.get("background")
    else:
        cells = spec
    if not isinstance(cells, list) or not cells:
        raise SvgForgeError(
            "iconsheet spec must be a non-empty list of element lists"
        )
    cols, cell = args.cols, args.cell
    rows = math.ceil(len(cells) / cols)
    root = core.new_document(cols * cell, rows * cell, background)
    for index, cell_elements in enumerate(cells):
        if not isinstance(cell_elements, list):
            raise SvgForgeError(f"cell {index} is not a list of elements")
        row, col = divmod(index, cols)
        group = ET.Element(core.tag(core.SVG_NS, "g"))
        group.set(
            "transform",
            "translate("
            f"{core.fmt_num(col * cell)} {core.fmt_num(row * cell)})",
        )
        for element_spec in cell_elements:
            group.append(core.make_element(element_spec, core.SVG_NS))
        root.append(group)
    core.save_document(root, args.output)
    if not args.quiet:
        print(args.output)
