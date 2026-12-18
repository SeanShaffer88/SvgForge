# SvgForge

A small, fast, CLI-first SVG generation and editing engine. It covers the
slice of a big vector editor (Inkscape and friends) that scripts and agents
actually need: programmatic shapes, text, paths, gradients, recolors,
resizes, merges, and icon sheets — for icons, diagrams, logos, and Godot
UI art.

The core is Python standard library only (xml.etree). No GUI, no network,
no runtime dependencies. Output is always a separate path: SvgForge never
edits a file in place.

## Install

```sh
pip install .
```

For PNG/PDF export (optional):

```sh
pip install ".[export]"
```

For development:

```sh
pip install -e ".[dev]"
python -m pytest
```

## Commands

Every shape command takes an input and an output. The input is an SVG
file, or `-new:W:H` to start from a fresh W×H canvas instead. Add
`--quiet` before the subcommand to silence the "wrote file" line.

### new — blank canvas

```sh
svgforge new icon.svg --width 64 --height 64 --background "#ffffff"
```

### rect — append a rectangle

```sh
svgforge rect icon.svg out.svg --x 4 --y 4 --width 56 --height 56 \
    --fill "#3366ff" --stroke "#000000" --stroke-width 2 --rx 8
svgforge rect -new:200:100 banner.svg --x 0 --y 0 --width 200 --height 100 \
    --fill "#222222"
```

### circle — append a circle

```sh
svgforge circle icon.svg out.svg --cx 32 --cy 32 --r 20 --fill "#ff5533"
```

### line — append a line

```sh
svgforge line icon.svg out.svg --x1 0 --y1 64 --x2 64 --y2 0 \
    --stroke "#000000" --stroke-width 3
```

### text — append text

```sh
svgforge text icon.svg out.svg --x 32 --y 40 --text "OK" --size 16 \
    --fill "#ffffff" --anchor middle --font sans-serif
```

`--size` sets `font-size`, `--font` sets `font-family`, and `--anchor`
(start, middle, end) sets `text-anchor`.

### path — append a path

```sh
svgforge path icon.svg out.svg --d "M8 56 L32 8 L56 56 Z" --fill "#33aa66"
```

At least one of `--fill` or `--stroke` is required.

### build — whole SVG from a JSON spec

```sh
svgforge build logo.json logo.svg
```

See "JSON spec format" below.

### recolor — replace a color everywhere

Replaces the color in every `fill`, `stroke`, and `stop-color` attribute.
Matching is case-insensitive (`#FF0000` matches `--from #ff0000`).

```sh
svgforge recolor logo.svg logo-blue.svg --from "#ff0000" --to "#0055ff"
```

### scale — resize the canvas

Sets the root `width`/`height` and keeps the `viewBox` on the original
coordinate space, so the artwork scales cleanly. With only `--width` (or
only `--height`), the other dimension follows the aspect ratio.

```sh
svgforge scale logo.svg logo-2x.svg --factor 2
svgforge scale logo.svg logo-wide.svg --width 512
```

### merge — nest one SVG into another

Copies the second SVG's content into the first as a `<g>` group,
optionally at an offset.

```sh
svgforge merge badge.svg star.svg badge-with-star.svg --x 40 --y 8
```

### iconsheet — grid sheet of small graphics

The spec is a JSON list with one list of elements per cell:

```sh
svgforge iconsheet glyphs.json sheet.svg --cols 4 --cell 48
```

### export — PNG or PDF (optional dependency)

Needs the `export` extra (CairoSVG) and a native Cairo library. If either
is missing, the command names the unavailable dependency and does not
write an output.

```sh
svgforge export logo.svg logo.png --format png
svgforge export logo.svg logo.pdf --format pdf
```

### info — size and element counts as JSON

```sh
svgforge info logo.svg
```

```json
{
  "width": "120",
  "height": "60",
  "viewBox": "0 0 120 60",
  "elements": {"svg": 1, "defs": 1, "linearGradient": 1, "stop": 2, "rect": 1},
  "total": 6
}
```

## JSON spec format

Used by `build` (and, per cell, by `iconsheet`):

```json
{
  "width": 120,
  "height": 60,
  "background": "#ffffff",
  "defs": [
    {"type": "linearGradient", "id": "fade",
     "from": "#ff0000", "to": "#0000ff",
     "x1": "0%", "y1": "0%", "x2": "100%", "y2": "0%"}
  ],
  "elements": [
    {"type": "rect", "x": 0, "y": 0, "width": 120, "height": 60,
     "fill": "url(#fade)"},
    {"type": "circle", "cx": 60, "cy": 30, "r": 12, "fill": "#ffffff"},
    {"type": "text", "x": 60, "y": 36, "text": "SF", "size": 14,
     "font": "sans-serif", "fill": "#222222", "text-anchor": "middle"},
    {"type": "path", "d": "M0 60 L120 0", "stroke": "#222222",
     "stroke-width": 2}
  ]
}
```

Rules:

- `width` and `height` are required; `background`, `defs`, and `elements`
  are optional. `background` paints a full-canvas rect first.
- Each element is an object with a `type` (`rect`, `circle`, `line`,
  `text`, `path`) plus its SVG attributes. Numbers may be JSON numbers or
  numeric strings.
- Friendly aliases: `size` means `font-size`, `font` means `font-family`,
  `stroke_width` means `stroke-width`. For `text` elements, the `text`
  key is the element content.
- A `linearGradient` def takes `id`, `from`, and `to` (stop colors at 0%
  and 100%), plus optional `x1`, `y1`, `x2`, `y2`. An explicit `stops`
  list of `{"offset": ..., "color": ...}` objects may replace
  `from`/`to`. Reference a gradient with `"fill": "url(#fade)"`.
- Colors are passed through exactly as given.
- For `iconsheet`, the spec is a list of element lists, one per cell:
  `[[{...}, {...}], [{...}], ...]`. An object of the form
  `{"cells": [...], "background": "#000000"}` is also accepted. Cells are
  placed row by row, each wrapped in a group translated to the cell's
  origin; element coordinates are relative to the cell.

## Design rules

- Small: one job per command, standard library only in the core.
- Fast: parse, change, write — no editor, no session, no plugins.
- Scriptable: plain arguments, JSON in and out, exit code 0 on success and
  a plain message on stderr with a non-zero exit on failure.
- Non-destructive: output is always a separate path; an input file is
  never modified, and using the same path for input and output is an
  error.
- Honest: numbers are written without trailing-zero noise (`2.5`, not
  `2.500`), colors are passed through as given, and escaping is handled
  by the XML library.
