# Changelog

## [Unreleased]

## [1.0.1] - 2026-12-18

### Added
-

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
- Reject output paths that refer to an input SVG or JSON file.
- Show a clear export error if the native Cairo library cannot load.

### Security
-

## [1.0.0] - 2026-12-17

### Added
- `new` command for blank SVG canvases with an optional background color.
- Shape commands `rect`, `circle`, `line`, `text`, and `path` that append one element to an existing file or to a fresh `-new:W:H` canvas.
- `build` command that builds a whole SVG from a JSON spec, including linear gradient defs referenced with `fill="url(#id)"`.
- `recolor` command that replaces a color in every `fill`, `stroke`, and `stop-color` attribute (case-insensitive match).
- `scale` command that sets the root width/height by factor or by target size and keeps the viewBox correct.
- `merge` command that nests one SVG's content into another as a group at an offset.
- `iconsheet` command that lays out per-cell element lists in a grid sheet.
- `export` command for PNG and PDF output through the optional `svgforge[export]` extra (cairosvg); without it, a plain error names the extra to install.
- `info` command that prints width, height, viewBox, and element counts by tag as JSON.
- Standard-library-only core (xml.etree): valid namespaced SVG output, numbers formatted without trailing-zero noise, colors passed through as given.
- Global `--quiet` flag; plain error messages on stderr with non-zero exit codes; output is always a separate path, never an in-place edit.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
