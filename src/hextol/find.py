"""Find where a color is inside a region.

``find_color`` returns a position to click, as ``(x, y)`` inside the region it
was given. hextol never sees the screen, so turning that into a screen position
is the caller's job: add the region's own left and top.
"""
from __future__ import annotations

import re

from hextol.compare import _check_tolerance, _image_pixels, _is_image
from hextol.convert import Color, to_rgb
from hextol.distance import get_method

# A matching pixel belongs to a solid area when at least this many of the 8
# pixels around it match too. Thin lines (2 neighbors) fall below it, while the
# straight edge of a solid shape (5 neighbors) stays in.
_MIN_NEIGHBORS = 5

_RUN = re.compile("1+")


def find_color(
    region, target: Color, tolerance: float = 10, method: str = "euclidean"
) -> tuple[int, int] | None:
    """Return the best ``(x, y)`` for ``target`` in ``region``, or ``None``.

    Picks the middle of the largest solid area of matching pixels, so thin
    lines, borders and stray pixels do not pull the answer away from a button.
    If nothing solid matches, it uses the largest group of whatever did match,
    which can be a single pixel.

    The result is always a pixel that is itself within ``tolerance``. When the
    exact middle is not (a ring, say), the closest one that belongs to the area
    is returned. Areas of equal size go to the one nearest the top.

    Args:
        region: Something with rows and columns: a PIL Image, an ``(H, W, 3)``
            numpy array, or a list of equally long rows of colors. A flat list
            of pixels is rejected, since it has no positions.
        target: The color to look for (hex string or RGB tuple).
        tolerance: Maximum allowed distance, 0-100, as in ``is_match``.
        method: Any method name ``is_match`` accepts.

    Examples:
        >>> region = [["#000000"] * 5 for _ in range(5)]
        >>> for y in (1, 2, 3):
        ...     region[y][2:5] = ["#FF0000"] * 3
        >>> find_color(region, "#FF0000")
        (3, 2)
        >>> find_color(region, "#00FF00") is None
        True
    """
    _check_tolerance(tolerance)
    fn = get_method(method)
    t = to_rgb(target)
    pixels, width = _as_grid(region)
    # Screens repeat colors, so judge each distinct one once.
    verdicts = {p: "1" if fn(to_rgb(p), t) <= tolerance else "0" for p in set(pixels)}
    mask = "".join([verdicts[p] for p in pixels])
    if "1" not in mask:
        return None
    # One integer per row, one bit per pixel, so a whole row is handled at once.
    rows = [int(mask[i : i + width], 2) for i in range(0, len(mask), width)]
    solid = _solid(rows)
    return _middle_of_largest(solid if any(solid) else rows, width)


def _as_grid(region) -> tuple[list, int]:
    """Normalize a region to ``(hashable pixels in row order, width)``."""
    if _is_image(region):
        pixels, width = _image_pixels(region), region.size[0]
    elif hasattr(region, "ndim"):  # numpy array, duck-typed
        if region.ndim != 3:
            raise ValueError(f"Array region must be shaped (H, W, 3), got {region.ndim} dimensions")
        pixels = [tuple(p) for p in region.reshape(-1, region.shape[-1]).tolist()]
        width = region.shape[1]
    else:
        pixels, width = _grid_from_rows(region)
    if not pixels:
        raise ValueError("Region is empty")
    return pixels, width


def _grid_from_rows(region) -> tuple[list, int]:
    try:
        rows = [row if isinstance(row, str) else list(row) for row in region]
    except TypeError:
        raise ValueError(f"Invalid region: {region!r}") from None
    for row in rows:
        if isinstance(row, str) or (row and isinstance(row[0], (int, float))):
            raise ValueError(
                "Region must be a list of rows, each a list of colors; "
                "a flat list of pixels has no positions"
            )
    if len({len(row) for row in rows}) > 1:
        raise ValueError("Every row in a region must be the same length")
    pixels = [p if isinstance(p, str) else tuple(p) for row in rows for p in row]
    return pixels, len(rows[0]) if rows else 0


def _solid(rows: list[int]) -> list[int]:
    """Keep only the bits with at least ``_MIN_NEIGHBORS`` of their 8 neighbors set.

    Shifting a row by one lines each pixel up with its neighbor. ``ones``,
    ``twos``, ``fours`` and ``eights`` are the binary digits of every pixel's
    neighbor count, added up for the whole row at once.
    """
    out = []
    for above, row, below in zip([0, *rows], rows, [*rows[1:], 0]):
        ones = twos = fours = eights = 0
        for bits in (
            above << 1, above, above >> 1, row << 1, row >> 1, below << 1, below, below >> 1
        ):
            carry = ones & bits
            ones ^= bits
            carry, twos = twos & carry, twos ^ carry
            carry, fours = fours & carry, fours ^ carry
            eights |= carry
        out.append(row & (eights | fours & (twos | ones)))  # a count of 5 or more
    return out


def _middle_of_largest(rows: list[int], width: int) -> tuple[int, int]:
    """Group touching bits (diagonals count) and return the largest group's middle."""
    runs = []  # (y, start, end) of each horizontal stretch, end exclusive
    parent = []  # union-find over runs; a root is always its group's first run

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    previous = range(0)
    for y, row in enumerate(rows):
        first = len(runs)
        if row:
            for m in _RUN.finditer(format(row, f"0{width}b")):
                parent.append(len(runs))
                runs.append((y, *m.span()))
        current = range(first, len(runs))
        skip = 0
        for i in current:
            _, start, end = runs[i]
            while skip < len(previous) and runs[previous[skip]][2] < start:
                skip += 1
            for j in previous[skip:]:
                if runs[j][1] > end:
                    break
                a, b = sorted((root(i), root(j)))
                parent[b] = a
        previous = current

    groups: dict[int, list] = {}
    for i, run in enumerate(runs):
        groups.setdefault(root(i), []).append(run)
    # max keeps the first of equals, which is the one nearest the top
    group = max(groups.values(), key=lambda g: sum(end - start for _, start, end in g))

    # Compare squared distances scaled by the pixel count, to stay in integers.
    count = sum(end - start for _, start, end in group)
    sum_x = sum((start + end - 1) * (end - start) // 2 for _, start, end in group)
    sum_y = sum(y * (end - start) for y, start, end in group)
    _, y, x = min(
        ((x * count - sum_x) ** 2 + (y * count - sum_y) ** 2, y, x)
        for y, start, end in group
        for x in (
            min(max(sum_x // count, start), end - 1),
            min(max(sum_x // count + 1, start), end - 1),
        )
    )
    return x, y
