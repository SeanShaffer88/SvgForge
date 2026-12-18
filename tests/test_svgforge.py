"""Tests for SvgForge: build SVGs through the CLI, parse them back."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from svgforge.cli import main

NS = "{http://www.w3.org/2000/svg}"
ROOT = Path(__file__).resolve().parent.parent


def run(*argv: object) -> None:
    """Run the CLI and require success."""
    assert main([str(a) for a in argv]) == 0


def parse(path: Path) -> ET.Element:
    return ET.parse(path).getroot()


def kids(root: ET.Element, name: str) -> list[ET.Element]:
    return [el for el in root if el.tag == NS + name]


def write_spec(tmp_path: Path, spec: object, name: str = "spec.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path


@pytest.fixture()
def canvas(tmp_path: Path) -> Path:
    out = tmp_path / "canvas.svg"
    run("new", out, "--width", 100, "--height", 80)
    return out


# --- new -------------------------------------------------------------------


def test_new_canvas(tmp_path: Path) -> None:
    out = tmp_path / "a.svg"
    run("new", out, "--width", 200, "--height", 150)
    root = parse(out)
    assert root.tag == NS + "svg"
    assert root.get("width") == "200"
    assert root.get("height") == "150"
    assert root.get("viewBox") == "0 0 200 150"
    assert 'xmlns="http://www.w3.org/2000/svg"' in out.read_text(encoding="utf-8")
    assert len(root) == 0


def test_new_background(tmp_path: Path) -> None:
    out = tmp_path / "a.svg"
    run("new", out, "--width", 10, "--height", 20, "--background", "#123456")
    root = parse(out)
    rects = kids(root, "rect")
    assert len(rects) == 1
    assert rects[0].get("fill") == "#123456"
    assert rects[0].get("width") == "10"
    assert rects[0].get("height") == "20"


# --- shape ops -------------------------------------------------------------


def test_rect_on_fresh_canvas(tmp_path: Path) -> None:
    out = tmp_path / "a.svg"
    run(
        "rect", "-new:200:100", out,
        "--x", 5, "--y", 6, "--width", 50, "--height", 40, "--fill", "red",
    )
    root = parse(out)
    assert root.get("width") == "200"
    rects = kids(root, "rect")
    assert len(rects) == 1
    assert rects[0].get("x") == "5"
    assert rects[0].get("fill") == "red"


def test_rect_append_with_stroke(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "b.svg"
    run(
        "rect", canvas, out,
        "--x", 1, "--y", 2, "--width", 30, "--height", 40, "--fill", "#00ff00",
        "--stroke", "black", "--stroke-width", 2.5, "--rx", 4,
    )
    rect = kids(parse(out), "rect")[0]
    assert rect.get("stroke") == "black"
    assert rect.get("stroke-width") == "2.5"  # no trailing-zero noise
    assert rect.get("rx") == "4"
    # The input file is left alone.
    assert len(kids(parse(canvas), "rect")) == 0


def test_circle(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "b.svg"
    run(
        "circle", canvas, out,
        "--cx", 50, "--cy", 40, "--r", 12, "--fill", "blue",
        "--stroke", "#111111", "--stroke-width", 1,
    )
    circle = kids(parse(out), "circle")[0]
    assert circle.get("cx") == "50"
    assert circle.get("r") == "12"
    assert circle.get("stroke") == "#111111"


def test_line(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "b.svg"
    run(
        "line", canvas, out,
        "--x1", 0, "--y1", 0, "--x2", 100, "--y2", 80,
        "--stroke", "green", "--stroke-width", 3,
    )
    line = kids(parse(out), "line")[0]
    assert line.get("x2") == "100"
    assert line.get("stroke") == "green"
    assert line.get("stroke-width") == "3"


def test_text(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "b.svg"
    run(
        "text", canvas, out,
        "--x", 10, "--y", 20, "--text", "A & B <ok>", "--size", 16,
        "--fill", "#222222", "--anchor", "middle", "--font", "sans-serif",
    )
    text = kids(parse(out), "text")[0]
    assert text.text == "A & B <ok>"  # escaping round-trips
    assert text.get("font-size") == "16"
    assert text.get("font-family") == "sans-serif"
    assert text.get("text-anchor") == "middle"


def test_path_fill_only(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "b.svg"
    run("path", canvas, out, "--d", "M0 0 L10 10 Z", "--fill", "purple")
    path = kids(parse(out), "path")[0]
    assert path.get("d") == "M0 0 L10 10 Z"
    assert path.get("fill") == "purple"


def test_path_needs_fill_or_stroke(
    canvas: Path, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    out = tmp_path / "b.svg"
    assert main(["path", str(canvas), str(out), "--d", "M0 0 L1 1"]) == 1
    assert "at least one of --fill or --stroke" in capsys.readouterr().err


def test_missing_input_file(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    out = tmp_path / "b.svg"
    code = main(
        ["rect", str(tmp_path / "nope.svg"), str(out),
         "--x", "0", "--y", "0", "--width", "1", "--height", "1", "--fill", "red"]
    )
    assert code == 1
    assert "no such file" in capsys.readouterr().err


def test_in_place_edit_refused(canvas: Path, capsys: pytest.CaptureFixture) -> None:
    code = main(
        ["rect", str(canvas), str(canvas),
         "--x", "0", "--y", "0", "--width", "1", "--height", "1", "--fill", "red"]
    )
    assert code == 1
    assert "never edits in place" in capsys.readouterr().err


# --- build -----------------------------------------------------------------


def test_build_with_gradient(tmp_path: Path) -> None:
    spec = write_spec(
        tmp_path,
        {
            "width": 120,
            "height": 60,
            "background": "#ffffff",
            "defs": [
                {
                    "type": "linearGradient",
                    "id": "fade",
                    "from": "#ff0000",
                    "to": "#0000ff",
                    "x1": "0%",
                    "y1": "0%",
                    "x2": "100%",
                    "y2": "0%",
                }
            ],
            "elements": [
                {"type": "rect", "x": 0, "y": 0, "width": 120, "height": 60,
                 "fill": "url(#fade)"},
                {"type": "circle", "cx": 60, "cy": 30, "r": 10, "fill": "#000000"},
            ],
        },
    )
    out = tmp_path / "built.svg"
    run("build", spec, out)
    root = parse(out)
    assert root.get("viewBox") == "0 0 120 60"
    defs = kids(root, "defs")
    assert len(defs) == 1
    grad = kids(defs[0], "linearGradient")[0]
    assert grad.get("id") == "fade"
    assert grad.get("x2") == "100%"
    stops = kids(grad, "stop")
    assert [s.get("offset") for s in stops] == ["0%", "100%"]
    assert [s.get("stop-color") for s in stops] == ["#ff0000", "#0000ff"]
    rects = kids(root, "rect")
    assert rects[-1].get("fill") == "url(#fade)"
    assert len(kids(root, "circle")) == 1


def test_build_text_aliases(tmp_path: Path) -> None:
    spec = write_spec(
        tmp_path,
        {
            "width": 80,
            "height": 30,
            "elements": [
                {"type": "text", "x": 4, "y": 20, "text": "Hi",
                 "size": 12, "font": "serif", "fill": "black"},
            ],
        },
    )
    out = tmp_path / "built.svg"
    run("build", spec, out)
    text = kids(parse(out), "text")[0]
    assert text.get("font-size") == "12"
    assert text.get("font-family") == "serif"
    assert text.text == "Hi"


def test_build_unknown_element(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    spec = write_spec(
        tmp_path,
        {"width": 10, "height": 10, "elements": [{"type": "star", "x": 1}]},
    )
    assert main(["build", str(spec), str(tmp_path / "x.svg")]) == 1
    assert "unknown element type" in capsys.readouterr().err


# --- recolor ---------------------------------------------------------------


def test_recolor(tmp_path: Path) -> None:
    spec = write_spec(
        tmp_path,
        {
            "width": 40,
            "height": 40,
            "defs": [
                {"type": "linearGradient", "id": "g",
                 "from": "#FF0000", "to": "#00ff00"}
            ],
            "elements": [
                {"type": "rect", "x": 0, "y": 0, "width": 40, "height": 40,
                 "fill": "#ff0000", "stroke": "#FF0000"},
                {"type": "circle", "cx": 20, "cy": 20, "r": 5, "fill": "#123123"},
            ],
        },
    )
    built = tmp_path / "built.svg"
    run("build", spec, built)
    out = tmp_path / "recolored.svg"
    run("recolor", built, out, "--from", "#ff0000", "--to", "#abcdef")
    root = parse(out)
    rect = kids(root, "rect")[0]
    assert rect.get("fill") == "#abcdef"  # lowercase attr matched
    assert rect.get("stroke") == "#abcdef"  # uppercase attr matched
    grad = kids(kids(root, "defs")[0], "linearGradient")[0]
    stops = kids(grad, "stop")
    assert stops[0].get("stop-color") == "#abcdef"  # stop-color replaced
    assert stops[1].get("stop-color") == "#00ff00"  # other color untouched
    assert kids(root, "circle")[0].get("fill") == "#123123"


# --- scale -----------------------------------------------------------------


def test_scale_factor(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "big.svg"
    run("scale", canvas, out, "--factor", 2)
    root = parse(out)
    assert root.get("width") == "200"
    assert root.get("height") == "160"
    assert root.get("viewBox") == "0 0 100 80"  # original space preserved


def test_scale_width_only(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "small.svg"
    run("scale", canvas, out, "--width", 50)
    root = parse(out)
    assert root.get("width") == "50"
    assert root.get("height") == "40"  # aspect kept


def test_scale_both_dimensions(canvas: Path, tmp_path: Path) -> None:
    out = tmp_path / "sized.svg"
    run("scale", canvas, out, "--width", 300, "--height", 90)
    root = parse(out)
    assert root.get("width") == "300"
    assert root.get("height") == "90"
    assert root.get("viewBox") == "0 0 100 80"


def test_scale_adds_viewbox_when_missing(tmp_path: Path) -> None:
    raw = tmp_path / "raw.svg"
    raw.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="10">'
        '<rect x="0" y="0" width="40" height="10" fill="red"/></svg>',
        encoding="utf-8",
    )
    out = tmp_path / "scaled.svg"
    run("scale", raw, out, "--factor", 3)
    root = parse(out)
    assert root.get("width") == "120"
    assert root.get("viewBox") == "0 0 40 10"


def test_scale_conflicting_args(
    canvas: Path, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    code = main(
        ["scale", str(canvas), str(tmp_path / "x.svg"),
         "--factor", "2", "--width", "10"]
    )
    assert code == 1
    assert "not both" in capsys.readouterr().err


# --- merge -----------------------------------------------------------------


def _make_doc(tmp_path: Path, name: str, fill: str) -> Path:
    spec = write_spec(
        tmp_path,
        {"width": 20, "height": 20,
         "elements": [{"type": "rect", "x": 0, "y": 0, "width": 20,
                       "height": 20, "fill": fill}]},
        name=f"{name}.json",
    )
    out = tmp_path / f"{name}.svg"
    run("build", spec, out)
    return out


def test_merge_with_offset(tmp_path: Path) -> None:
    base = _make_doc(tmp_path, "base", "red")
    over = _make_doc(tmp_path, "over", "blue")
    out = tmp_path / "merged.svg"
    run("merge", base, over, out, "--x", 10, "--y", 20)
    root = parse(out)
    groups = kids(root, "g")
    assert len(groups) == 1
    assert groups[0].get("transform") == "translate(10 20)"
    nested = kids(groups[0], "rect")
    assert len(nested) == 1
    assert nested[0].get("fill") == "blue"
    assert kids(root, "rect")[0].get("fill") == "red"  # base content kept


def test_merge_no_offset(tmp_path: Path) -> None:
    base = _make_doc(tmp_path, "base", "red")
    over = _make_doc(tmp_path, "over", "blue")
    out = tmp_path / "merged.svg"
    run("merge", base, over, out)
    group = kids(parse(out), "g")[0]
    assert group.get("transform") is None


# --- iconsheet -------------------------------------------------------------


def test_iconsheet(tmp_path: Path) -> None:
    cells = [
        [{"type": "rect", "x": 0, "y": 0, "width": 10, "height": 10,
          "fill": "red"}],
        [{"type": "circle", "cx": 5, "cy": 5, "r": 4, "fill": "green"}],
        [{"type": "rect", "x": 1, "y": 1, "width": 8, "height": 8,
          "fill": "blue"}],
        [{"type": "circle", "cx": 5, "cy": 5, "r": 3, "fill": "black"}],
        [{"type": "rect", "x": 2, "y": 2, "width": 6, "height": 6,
          "fill": "gold"}],
    ]
    spec = write_spec(tmp_path, cells)
    out = tmp_path / "sheet.svg"
    run("iconsheet", spec, out, "--cols", 2, "--cell", 24)
    root = parse(out)
    assert root.get("width") == "48"  # 2 cols * 24
    assert root.get("height") == "72"  # 3 rows * 24
    groups = kids(root, "g")
    assert len(groups) == 5
    # Cell index 3 is row 1, col 1.
    assert groups[3].get("transform") == "translate(24 24)"
    assert groups[0].get("transform") == "translate(0 0)"
    assert kids(groups[1], "circle")[0].get("fill") == "green"


# --- info ------------------------------------------------------------------


def test_info(canvas: Path, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    out = tmp_path / "b.svg"
    run(
        "--quiet", "rect", canvas, out,
        "--x", 0, "--y", 0, "--width", 10, "--height", 10, "--fill", "red",
    )
    run("info", out)
    data = json.loads(capsys.readouterr().out)
    assert data["width"] == "100"
    assert data["height"] == "80"
    assert data["viewBox"] == "0 0 100 80"
    assert data["elements"]["rect"] == 1
    assert data["elements"]["svg"] == 1
    assert data["total"] == 2


# --- export ----------------------------------------------------------------


def test_export_missing_dependency(
    canvas: Path, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    if importlib.util.find_spec("cairosvg") is not None:
        pytest.skip("cairosvg is installed in this environment")
    out = tmp_path / "x.png"
    assert main(["export", str(canvas), str(out), "--format", "png"]) == 1
    err = capsys.readouterr().err
    assert "svgforge[export]" in err
    assert not out.exists()


def test_export_png_when_available(canvas: Path, tmp_path: Path) -> None:
    if importlib.util.find_spec("cairosvg") is None:
        pytest.skip("cairosvg not installed")
    out = tmp_path / "x.png"
    run("export", canvas, out, "--format", "png")
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_export_pdf_when_available(canvas: Path, tmp_path: Path) -> None:
    if importlib.util.find_spec("cairosvg") is None:
        pytest.skip("cairosvg not installed")
    out = tmp_path / "x.pdf"
    before = canvas.read_bytes()
    run("export", canvas, out, "--format", "pdf")
    assert out.read_bytes().startswith(b"%PDF-")
    assert canvas.read_bytes() == before


# --- entry points ----------------------------------------------------------


def test_python_module_smoke(tmp_path: Path) -> None:
    out = tmp_path / "smoke.svg"
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    proc = subprocess.run(
        [sys.executable, "-m", "svgforge", "new", str(out),
         "--width", "10", "--height", "10"],
        capture_output=True, text=True, cwd=ROOT, env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert parse(out).get("width") == "10"


@pytest.mark.parametrize(
    ("op", "payload", "flags"),
    [
        ("build", {"width": 64, "height": 64}, []),
        ("iconsheet", [[]], ["--cols", "1", "--cell", "24"]),
    ],
)
def test_spec_writer_preserves_input(tmp_path, capsys, op, payload, flags):
    spec = write_spec(tmp_path, payload)
    before = spec.read_bytes()
    assert main([op, str(spec), str(spec), *flags]) == 1
    assert "output must differ from input" in capsys.readouterr().err
    assert spec.read_bytes() == before


def test_export_refuses_input_path(canvas, capsys):
    before = canvas.read_bytes()
    assert main(["export", str(canvas), str(canvas), "--format", "png"]) == 1
    assert "output must differ from input" in capsys.readouterr().err
    assert canvas.read_bytes() == before


def test_edit_refuses_existing_file_alias(canvas, tmp_path, capsys):
    alias = tmp_path / "alias.svg"
    try:
        os.link(canvas, alias)
    except OSError as exc:
        pytest.skip(f"file links not available: {exc}")
    before = canvas.read_bytes()
    assert main(["scale", str(canvas), str(alias), "--factor", "2"]) == 1
    assert "output must differ from input" in capsys.readouterr().err
    assert canvas.read_bytes() == alias.read_bytes() == before


def test_export_reports_unavailable_cairo(canvas, tmp_path, capsys, monkeypatch):
    import builtins

    real_import = builtins.__import__

    def import_without_cairo(name, *args, **kwargs):
        if name == "cairosvg":
            raise OSError("Native library unavailable")
        return real_import(name, *args, **kwargs)

    out = tmp_path / "image.png"
    with monkeypatch.context() as m:
        m.setattr(builtins, "__import__", import_without_cairo)
        assert main(["export", str(canvas), str(out), "--format", "png"]) == 1
    assert "loadable native Cairo library" in capsys.readouterr().err
    assert not out.exists()
