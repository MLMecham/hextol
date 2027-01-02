"""Tolerance-based color comparison — hextol's flagship module.

``is_match`` always returns a plain ``bool``. For per-pixel detail use
``distances`` or ``match_mask``.

A *sample* may be a single color (hex string or RGB tuple) or a collection of
pixels: a list of colors, a PIL Image (duck-typed, so PIL is never imported), or a numpy array shaped ``(3,)``, ``(N, 3)``, or ``(H, W, 3)``
(duck-typed via ``.ndim`` — numpy is never required). RGBA pixels are accepted;
alpha is ignored.
"""
from __future__ import annotations

from typing import Sequence, Union

from hextol.convert import Color, to_rgb
from hextol.distance import get_method

Sample = Union[Color, Sequence[Color]]

AGGREGATES = ("majority", "all", "any", "average")


def _is_image(sample) -> bool:
    """Whether ``sample`` looks like a PIL Image (PIL is never imported)."""
    return hasattr(sample, "get_flattened_data") or hasattr(sample, "getdata")


def _image_pixels(image) -> list:
    """Pixels of a PIL Image in row order."""
    # Pillow 14 removes getdata; older versions do not have the replacement.
    read = getattr(image, "get_flattened_data", None) or image.getdata
    pixels = list(read())
    if pixels and not isinstance(pixels[0], (tuple, list)):
        raise ValueError("Image must be RGB or RGBA (convert with .convert('RGB'))")
    return pixels


def _as_pixels(sample) -> tuple[list, bool]:
    """Normalize a sample to ``(list_of_colors, is_single)``.

    The colors are not validated yet; ``_judge`` does that. An empty sample is
    rejected here, since no verdict about zero pixels would mean anything.
    """
    pixels, single = _read_pixels(sample)
    if not pixels:
        raise ValueError("Region is empty")
    return pixels, single


def _read_pixels(sample) -> tuple[list, bool]:
    if isinstance(sample, str):
        return [sample], True
    if _is_image(sample):
        return _image_pixels(sample), False
    if hasattr(sample, "ndim"):  # numpy array, duck-typed
        if sample.ndim == 1:
            color = tuple(sample.tolist())
            return [color] if color else [], True
        if sample.ndim == 2:
            return [tuple(p) for p in sample.tolist()], False
        if sample.ndim == 3:
            flat = sample.reshape(-1, sample.shape[-1]).tolist()
            return [tuple(p) for p in flat], False
        raise ValueError(f"Array sample must have 1-3 dimensions, got {sample.ndim}")
    try:
        items = list(sample)
    except TypeError:
        raise ValueError(f"Invalid sample: {sample!r}") from None
    if items and isinstance(items[0], (int, float)):
        return [items], True
    return items, False


def _judge(pixels: list, target: Color, fn) -> list[float]:
    """Distance from ``target`` for every pixel, in order.

    Screens repeat a few colors many times over, so each distinct color is
    worked out once and looked up after that.
    """
    t = to_rgb(target)
    try:
        known = {p: fn(to_rgb(p), t) for p in dict.fromkeys(pixels)}
    except TypeError:  # colors given as lists cannot be dictionary keys
        return [fn(to_rgb(p), t) for p in pixels]
    return [known[p] for p in pixels]


def distances(sample: Sample, target: Color, method: str = "euclidean", normalize: bool = True):
    """Distance from ``target``, per pixel.

    Returns a single float for a single-color sample, or a list of floats
    (one per pixel) for a region sample. An empty region raises ``ValueError``.

    By default distances are on the normalized 0-100 scale. Pass
    ``normalize=False`` for the method's raw value (e.g. actual straight-line
    RGB distance for ``"euclidean"``, max per-channel difference in 0..255 for
    ``"channel"``). The raw formulas are also directly available as
    ``hextol.distance.<method>.raw``.

    Examples:
        >>> round(distances("#000000", "#FFFFFF"))
        100
        >>> round(distances("#000000", "#FFFFFF", normalize=False))
        442
        >>> distances([(0, 0, 0), (255, 255, 255)], "#000000")
        [0.0, 100.0]
    """
    fn = get_method(method, raw=not normalize)
    pixels, single = _as_pixels(sample)
    dists = _judge(pixels, target, fn)
    return dists[0] if single else dists


def match_mask(
    sample: Sample,
    target: Color,
    tolerance: float = 10,
    method: str = "euclidean",
) -> list[bool]:
    """Per-pixel match verdicts: ``True`` where within ``tolerance`` of ``target``.

    Always returns a list (length 1 for a single-color sample). ``tolerance``
    is on the normalized 0-100 scale, as everywhere tolerance appears. An empty
    region raises ``ValueError``.
    """
    _check_tolerance(tolerance)
    fn = get_method(method)
    pixels, _ = _as_pixels(sample)
    return [d <= tolerance for d in _judge(pixels, target, fn)]


def is_match(
    sample: Sample,
    target: Color,
    tolerance: float = 10,
    method: str = "euclidean",
    aggregate: str | float = "majority",
) -> bool:
    """Return whether ``sample`` matches ``target`` within ``tolerance``.

    The flagship function: always returns a plain ``bool``, for single colors
    and whole regions alike. ``tolerance`` is on the normalized 0-100 scale
    (0 = only an exact match passes, 100 = anything passes) and means roughly
    the same strictness under every ``method`` except ``"hue"``, which measures
    an angle and needs its own number. The comparison is inclusive
    (distance equal to ``tolerance`` passes). An empty region raises
    ``ValueError`` under every ``aggregate``.

    Args:
        sample: A single color or a region (see module docstring for forms).
        target: The expected color (hex string or RGB tuple).
        tolerance: Maximum allowed distance, 0-100.
        method: ``"channel"``, ``"euclidean"``, ``"weighted"``, or ``"hue"``
            — see ``hextol.distance`` for when to use which.
        aggregate: How a region collapses to one verdict (ignored for a
            single-color sample):

            - ``"majority"`` (default) — more than half of the pixels are
              individually within tolerance. Robust to icon edges and
              anti-aliasing without letting a half-wrong region pass.
            - ``"all"`` — every pixel within tolerance.
            - ``"any"`` — at least one pixel within tolerance.
            - ``"average"`` — mean distance across the region is within
              tolerance.
            - a number above 0, up to 1 — at least that share of the pixels
              are individually within tolerance (``0.3`` means 30%).

    Examples:
        >>> is_match("#3B82F6", "#3A80F0", tolerance=5)
        True
        >>> is_match([(0, 0, 0), (2, 2, 2), (250, 250, 250)], "#000000", tolerance=5)
        True
        >>> bar = ["#FF0000"] * 3 + ["#202020"] * 7  # a health bar, 30% full
        >>> is_match(bar, "#FF0000", aggregate=0.3)
        True
        >>> is_match("#1D417B", "#3B82F6", tolerance=5, method="hue")  # same blue, half as bright
        True
    """
    _check_tolerance(tolerance)
    _check_aggregate(aggregate)
    fn = get_method(method)
    pixels, single = _as_pixels(sample)
    dists = _judge(pixels, target, fn)
    if single:
        return dists[0] <= tolerance
    if aggregate == "average":
        return sum(dists) / len(dists) <= tolerance
    within = sum(d <= tolerance for d in dists)
    if aggregate == "all":
        return within == len(dists)
    if aggregate == "any":
        return within > 0
    if aggregate == "majority":
        return within * 2 > len(dists)
    # Divide rather than multiply: 0.07 * 100 is slightly above 7 in floating
    # point, which would fail a region sitting exactly on its share.
    return within / len(dists) >= aggregate


def _check_aggregate(aggregate) -> None:
    if isinstance(aggregate, str):
        if aggregate in AGGREGATES:
            return
    elif isinstance(aggregate, (int, float)) and not isinstance(aggregate, bool):
        if 0 < aggregate <= 1:
            return
        raise ValueError(
            f"A numeric aggregate is a share of pixels above 0, up to 1 "
            f"(0.3 means 30%), got {aggregate!r}"
        )
    valid = ", ".join(AGGREGATES)
    raise ValueError(
        f"Unknown aggregate {aggregate!r}; valid aggregates: {valid}, "
        f"or a share of pixels such as 0.3"
    )


def _check_tolerance(tolerance) -> None:
    if not isinstance(tolerance, (int, float)) or tolerance < 0:
        raise ValueError(f"tolerance must be a non-negative number, got {tolerance!r}")
