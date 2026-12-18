"""`svgforge info`: print size, viewBox, and element counts as JSON."""

from __future__ import annotations

import argparse
import json

from .. import core


def run(args: argparse.Namespace) -> None:
    root = core.load_document(args.input)
    counts = core.count_elements(root)
    data = {
        "width": root.get("width"),
        "height": root.get("height"),
        "viewBox": root.get("viewBox"),
        "elements": counts,
        "total": sum(counts.values()),
    }
    print(json.dumps(data, indent=2))
