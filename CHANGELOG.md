# Changelog

<!--next-version-placeholder-->

## v0.4.1 (01/01/2027)

- Fixed `find_color` picking a border 2 or 3 pixels thick over a smaller button.
  Borders up to 3 pixels thick are now ignored when the button is at least 4x4.
  A thicker border can still win if it covers more pixels. On buttons with text
  the returned point may move by a few pixels.
- An empty image or array now raises `ValueError` ("Region is empty") from
  `is_match`, `match_mask` and `distances`, as an empty list already did. Before,
  `is_match` could return `True`, return `False` or raise `ZeroDivisionError`
  depending on `aggregate`, and the other two returned an empty list.

## v0.4.0 (01/01/2027)

- `hextol.find_color(region, target, tolerance, method)`: where a color is, as
  `(x, y)` inside the region, or `None`. Picks the middle of the largest solid
  area, ignores thin lines, and always returns a pixel that matches.
- Regions are judged faster: each distinct color is worked out once instead of
  once per pixel. Answers are unchanged.
- Pillow images no longer go through `getdata`, which Pillow 14 removes.
- `is_match(aggregate=0.3)`: pass a number above 0, up to 1, to require at least
  that share of a region's pixels. The named aggregates are unchanged.
- `method="hue"`: compares position on the color wheel and ignores brightness,
  for a color that may be dimmed or in shadow. Needs its own tolerance. Grays
  have no hue, so they are compared with each other by lightness. Added to
  `hextol-gui` and the browser explorer too.
- Fixed `tolerance=100` rejecting black against white under `euclidean`, where
  rounding put the distance a hair above 100.

## v0.3.0 (31/12/2026)

- `hextol.gui` + `hextol-gui` command: tkinter comparison explorer, now two
  tabs sharing one tolerance slider, one per form of sample `is_match` accepts.
  Dark theme matching the hextol branding. Never imported by `import hextol`;
  core UI is stdlib-only.
- **Color** tab: pick two colors, drag the tolerance slider, and watch all
  three methods judge the pair side by side (normalized + raw distances, live
  match/miss verdicts, gradient strip).
- **Region** tab: capture a screen rectangle or load an image, then read the
  whole method x aggregate grid at once against a target color. Shows the two
  numbers every verdict derives from (share of pixels individually within
  tolerance, and mean distance), with aggregate columns ordered loosest first
  so a MATCH fills in from the left. A region is held as plain RGB tuples and
  judged by hextol itself, so the analysis path needs no extras; PNG and GIF
  load through tkinter alone.
- Screen picker in the explorer (needs Pillow): freeze-frame screenshot with a
  magnifier loupe (pixel grid, center highlight, live hex badge); click to
  sample, Esc or right-click to cancel. Region capture reuses the same freeze
  with a drag-out rectangle and dimmed surroundings.

## v0.2.0 (19/07/2026)

- `hextol.gradient.build_gradient(color_a, color_b, steps, space)` — ordered
  hex ramps in RGB or HSL space (HSL interpolates hue along the shorter arc).
- `hextol.extract.dominant_color(image, k)` — dominant colors via hand-rolled
  numpy k-means, largest cluster first; accepts file paths, PIL Images, and
  numpy arrays; subsamples large inputs; deterministic by default (`seed=0`).
  Requires the new `[extract]` extra (numpy + Pillow). `[all]` extra added.
- `hextol.cluster.group_similar(colors, tolerance, method)` — tolerance-based
  dedupe via greedy leader clustering; luminance-sorted input makes results
  order-independent; no chaining through intermediate colors. Zero-dep.

## v0.1.0 (19/07/2026)

Phase 1 of PLAN.md — the zero-dependency comparison core:

- `hextol.is_match(sample, target, tolerance, method, aggregate)` — flagship
  comparison; single colors and regions, always returns `bool`.
- `hextol.compare.distances` / `match_mask` — per-pixel detail;
  `distances(normalize=False)` returns raw method values.
- `hextol.distance` — `channel`, `euclidean`, `weighted` (redmean), all
  normalized to a shared 0–100 scale; raw formulas at `<method>.raw`.
- `hextol.convert` — hex ↔ RGB ↔ HSL, CSS shorthand (`#3BF`) support.
- Samples duck-type PIL Images and numpy arrays without importing either.

## v0.0.1 (19/07/2026)

- Project scaffolding for `hextol` — package renamed out of the template stage.
