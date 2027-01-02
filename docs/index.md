# hextol

**Hexadecimal tolerance** — compare colors within a tolerance. Built as a
zero-dependency support package for
[KeyDaemon](https://mlmecham.github.io/keydaemon/), and for anywhere else hex
values need comparing.

## Install

```bash
pip install hextol          # color/region comparison — zero dependencies
pip install hextol[extract] # + dominant-color extraction (numpy, Pillow)
```

## Quick start

```python
from hextol import is_match

# single colors — hex strings and RGB tuples mix freely
is_match("#3B82F6", (59, 128, 240), tolerance=10)            # True

# a perceptual method for human-picked reference colors
is_match("#3B82F6", "#2F7BEE", tolerance=10, method="weighted")

# whole regions (list of pixels, PIL Image, or numpy array)
pixels = [(58, 129, 245), (60, 131, 247), (10, 10, 10)]
is_match(pixels, "#3B82F6", tolerance=10, aggregate="majority")

# at least 30% of the region
is_match(pixels, "#3B82F6", tolerance=10, aggregate=0.3)

# the same color in shadow
is_match("#1D417B", "#3B82F6", tolerance=5, method="hue")    # True
```

Need to know where a color is, not just whether it is there?

```python
from hextol import find_color

find_color(region, "#3B82F6", tolerance=10)   # (x, y) inside the region, or None
```

It picks the middle of the largest solid area and ignores borders up to 3 pixels
thick. A thicker border can win if it covers more pixels than the button. `region`
needs rows and columns: a PIL Image, an `(H, W, 3)` numpy array, or a list of rows.

`tolerance` is on a normalized **0–100 scale** under every method — 0 passes
only exact matches, 100 passes anything, and switching `method` doesn't require
re-tuning the number. The exception is `"hue"`, which measures an angle on the
color wheel: 5 allows 9 degrees.

## Which method, which tolerance?

| Situation | method | tolerance |
|---|---|---|
| Near-exact pixel check | `"channel"` | 1–5 |
| "Does this look roughly like X" | `"euclidean"` | 10–25 |
| Matching a human-picked color | `"weighted"` | 10–25 |
| Same color, different brightness | `"hue"` | 3–8 |

`"hue"` also ignores how vivid a color is, so a pale pink can match a deep red.
Black, white and grays have no hue: they never match a real color (below a
tolerance of 100), and are compared with each other by lightness.

Need raw (unnormalized) distances? `hextol.compare.distances(..., normalize=False)`
or `hextol.distance.euclidean.raw(a, b)`.

Not sure which to pick? Try the **[comparison explorer](demo.md)** right here
in your browser (with screen picking on Chrome/Edge), or run `hextol-gui`
locally for the same tool as a desktop app with a magnifier loupe.

## Development install

```bash
git clone https://github.com/MLMecham/hextol
cd hextol
uv sync --extra dev
uv run pytest
```
