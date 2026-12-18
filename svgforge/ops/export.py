"""`svgforge export`: rasterize to PNG or PDF via optional cairosvg."""

from __future__ import annotations

import argparse
from pathlib import Path

from .. import core
from ..errors import SvgForgeError


def run(args: argparse.Namespace) -> None:
    core.check_separate(args.input, args.output)
    try:
        import cairosvg
    except ImportError:
        raise SvgForgeError(
            "export needs the optional cairosvg package: "
            "pip install svgforge[export]"
        ) from None
    except OSError as exc:
        raise SvgForgeError(
            f"export needs a loadable native Cairo library: {exc}"
        ) from exc
    source = Path(args.input)
    if not source.is_file():
        raise SvgForgeError(f"no such file: {args.input}")
    data = source.read_bytes()
    try:
        if args.format == "png":
            cairosvg.svg2png(bytestring=data, write_to=args.output)
        else:
            cairosvg.svg2pdf(bytestring=data, write_to=args.output)
    except Exception as exc:
        raise SvgForgeError(f"export failed: {exc}") from exc
    if not args.quiet:
        print(args.output)
