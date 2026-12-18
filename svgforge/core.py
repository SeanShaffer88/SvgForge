"""Shared SVG document helpers: load, build, save, element factories.

Everything here is standard library only (xml.etree). Documents are built
with the SVG default namespace so output is valid, namespaced SVG.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from .errors import SvgForgeError

SVG_NS = "http://www.w3.org/2000/svg"

ELEMENT_TYPES = ("rect", "circle", "line", "text", "path")

# Friendly spec/CLI aliases -> real SVG attribute names.
ATTR_ALIASES = {
    "size": "font-size",
    "font": "font-family",
    "stroke_width": "stroke-width",
    "strokeWidth": "stroke-width",
}

_NEW_RE = re.compile(r"^-?new:([^:]+):([^:]+)$")
_NUM_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")


def fmt_num(value: float | int) -> str:
    """Format a number without trailing-zero noise: 10.0 -> '10', 2.50 -> '2.5'."""
    if isinstance(value, bool):
        raise SvgForgeError(f"not a number: {value!r}")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer() and abs(value) < 1e15:
            return str(int(value))
        return repr(value)
    raise SvgForgeError(f"not a number: {value!r}")


def fmt_value(value: object) -> str:
    """Format an attribute value: numbers via fmt_num, the rest as-is."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return fmt_num(value)
    return str(value)


def parse_num(text: str, what: str = "number") -> float:
    """Parse a plain number (int-looking text stays exact via float)."""
    try:
        return float(text)
    except (TypeError, ValueError):
        raise SvgForgeError(f"bad {what}: {text!r}") from None


def as_num(value: object, what: str = "number") -> float | int:
    """Coerce a JSON value to a number: numbers pass, strings parse."""
    if isinstance(value, bool):
        raise SvgForgeError(f"bad {what}: {value!r}")
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        return parse_num(value, what)
    raise SvgForgeError(f"bad {what}: {value!r}")


def parse_length(value: str | None) -> float | None:
    """Parse the leading number of a length like '100', '100px', '50%'."""
    if value is None:
        return None
    m = _NUM_RE.match(value)
    if not m:
        return None
    return float(m.group(1))


def tag(ns: str, name: str) -> str:
    """Qualify an element name with a namespace, if any."""
    return f"{{{ns}}}{name}" if ns else name


def local_name(qualified: str) -> str:
    """Strip the namespace from a qualified tag name."""
    return qualified.rsplit("}", 1)[-1]


def root_ns(root: ET.Element) -> str:
    """Return the namespace URI of a parsed root element ('' if none)."""
    if root.tag.startswith("{"):
        return root.tag[1:].split("}", 1)[0]
    return ""


def new_document(
    width: float | int, height: float | int, background: str | None = None
) -> ET.Element:
    """Create a fresh <svg> root with width, height, and a matching viewBox."""
    root = ET.Element(tag(SVG_NS, "svg"))
    root.set("width", fmt_num(width))
    root.set("height", fmt_num(height))
    root.set("viewBox", f"0 0 {fmt_num(width)} {fmt_num(height)}")
    if background is not None:
        root.append(
            make_element(
                {
                    "type": "rect",
                    "x": 0,
                    "y": 0,
                    "width": width,
                    "height": height,
                    "fill": background,
                },
                SVG_NS,
            )
        )
    return root


def load_document(path: str) -> ET.Element:
    """Parse an SVG file and return its root, with plain errors."""
    p = Path(path)
    if not p.is_file():
        raise SvgForgeError(f"no such file: {path}")
    try:
        root = ET.parse(p).getroot()
    except ET.ParseError as exc:
        raise SvgForgeError(f"cannot parse {path}: {exc}") from exc
    if local_name(root.tag) != "svg":
        raise SvgForgeError(f"not an SVG file: {path}")
    return root


def is_new_spec(spec: str) -> bool:
    """True for the fresh-canvas input syntax '-new:W:H' (dash optional)."""
    return bool(_NEW_RE.match(spec))


def load_input(spec: str) -> ET.Element:
    """Load an input: a file path, or '-new:W:H' for a fresh canvas."""
    m = _NEW_RE.match(spec)
    if m:
        width = parse_num(m.group(1), "canvas width")
        height = parse_num(m.group(2), "canvas height")
        return new_document(width, height)
    if spec.startswith("-new") or spec.startswith("new:"):
        raise SvgForgeError("fresh canvas syntax is -new:WIDTH:HEIGHT")
    return load_document(spec)


def check_separate(
    input_path: str, output_path: str, *, allow_new_spec: bool = False
) -> None:
    """Reject outputs that name an input, including existing file aliases."""
    if allow_new_spec and is_new_spec(input_path):
        return
    source, output = Path(input_path), Path(output_path)
    try:
        same = source.resolve() == output.resolve()
        if not same:
            try:
                same = source.samefile(output)
            except FileNotFoundError:
                pass
    except (OSError, RuntimeError) as exc:
        raise SvgForgeError(f"cannot check output path {output}: {exc}") from exc
    if same:
        raise SvgForgeError(
            f"output must differ from input (never edits in place): {input_path}"
        )


def save_document(root: ET.Element, path: str) -> None:
    """Write a document as UTF-8 XML with a declaration, indented."""
    ns = root_ns(root)
    if ns:
        ET.register_namespace("", ns)
    ET.indent(root, space="  ")
    out = Path(path)
    if out.parent != Path(""):
        out.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)


def make_element(spec: dict, ns: str = SVG_NS) -> ET.Element:
    """Build one element from a spec dict: {'type': 'rect', ...attrs}.

    Keys map to SVG attributes, with aliases in ATTR_ALIASES (size ->
    font-size, font -> font-family). For text elements, the 'text' key is
    the element content, not an attribute. Escaping is left to the XML
    library.
    """
    if not isinstance(spec, dict) or "type" not in spec:
        raise SvgForgeError(f"element spec needs a 'type': {spec!r}")
    etype = spec["type"]
    if etype not in ELEMENT_TYPES:
        raise SvgForgeError(
            f"unknown element type: {etype!r} "
            f"(want one of: {', '.join(ELEMENT_TYPES)})"
        )
    el = ET.Element(tag(ns, etype))
    for key, value in spec.items():
        if key in ("type", "text"):
            continue
        el.set(ATTR_ALIASES.get(key, key), fmt_value(value))
    if etype == "text":
        if "text" not in spec:
            raise SvgForgeError("text element needs a 'text' value")
        el.text = str(spec["text"])
    return el


def make_linear_gradient(spec: dict, ns: str = SVG_NS) -> ET.Element:
    """Build a <linearGradient> from {'id', 'from', 'to', x1/y1/x2/y2}.

    'from' and 'to' are the stop colors at offsets 0% and 100%. An explicit
    'stops' list of {'offset', 'color'} dicts may be given instead.
    """
    if not isinstance(spec, dict) or "id" not in spec:
        raise SvgForgeError(f"gradient def needs an 'id': {spec!r}")
    grad = ET.Element(tag(ns, "linearGradient"))
    grad.set("id", str(spec["id"]))
    for axis in ("x1", "y1", "x2", "y2"):
        if axis in spec:
            grad.set(axis, fmt_value(spec[axis]))
    stops = spec.get("stops")
    if stops is None:
        if "from" not in spec or "to" not in spec:
            raise SvgForgeError("gradient def needs 'from' and 'to' colors")
        stops = [
            {"offset": "0%", "color": spec["from"]},
            {"offset": "100%", "color": spec["to"]},
        ]
    for stop_spec in stops:
        color = stop_spec.get("color", stop_spec.get("stop-color"))
        if color is None:
            raise SvgForgeError(f"gradient stop needs a 'color': {stop_spec!r}")
        stop = ET.SubElement(grad, tag(ns, "stop"))
        stop.set("offset", fmt_value(stop_spec.get("offset", "0%")))
        stop.set("stop-color", str(color))
        if "opacity" in stop_spec:
            stop.set("stop-opacity", fmt_value(stop_spec["opacity"]))
    return grad


def make_defs(defs: list, ns: str = SVG_NS) -> ET.Element:
    """Build a <defs> element from a list of def specs (gradients only)."""
    defs_el = ET.Element(tag(ns, "defs"))
    for spec in defs:
        dtype = spec.get("type") if isinstance(spec, dict) else None
        if dtype != "linearGradient":
            raise SvgForgeError(
                f"unsupported def type: {dtype!r} (only linearGradient)"
            )
        defs_el.append(make_linear_gradient(spec, ns))
    return defs_el


def root_size(root: ET.Element) -> tuple[float, float]:
    """Current canvas size: width/height attrs, falling back to viewBox."""
    width = parse_length(root.get("width"))
    height = parse_length(root.get("height"))
    if width is None or height is None:
        view_box = root.get("viewBox")
        if view_box:
            parts = view_box.replace(",", " ").split()
            if len(parts) == 4:
                if width is None:
                    width = parse_length(parts[2])
                if height is None:
                    height = parse_length(parts[3])
    if width is None or height is None:
        raise SvgForgeError("cannot tell the current size (no width/height/viewBox)")
    return width, height


def count_elements(root: ET.Element) -> dict[str, int]:
    """Count every element in the tree by local tag name."""
    counts: dict[str, int] = {}
    for el in root.iter():
        name = local_name(el.tag)
        counts[name] = counts.get(name, 0) + 1
    return counts


def load_json(path: str) -> object:
    """Read a JSON spec file, with plain errors."""
    p = Path(path)
    if not p.is_file():
        raise SvgForgeError(f"no such file: {path}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SvgForgeError(f"bad JSON in {path}: {exc}") from exc
