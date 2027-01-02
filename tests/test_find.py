import random
import warnings

import pytest

import hextol
from hextol.compare import is_match
from hextol.distance import METHODS
from hextol.find import find_color

RED, DARK = "#FF0000", "#101010"


def grid(*rows):
    """Build a region from strings: # is red, anything else is dark."""
    return [[RED if c == "#" else DARK for c in row] for row in rows]


def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)}


def region_of(points, width, height):
    return [[RED if (x, y) in points else DARK for x in range(width)] for y in range(height)]


def reference(points):
    """The rule spelled out one pixel at a time, to check the row version against."""
    around = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    patches = set()
    for x, y in points:
        patch = rect(x, y, 4, 4)
        if patch <= points:
            patches |= patch
    solid = {(x, y) for x, y in points if sum((x + a, y + b) in points for a, b in around) >= 5}
    left = patches or solid or set(points)
    largest = []
    for start in sorted(left, key=lambda p: (p[1], p[0])):
        if start not in left:
            continue
        left.discard(start)
        group, todo = [], [start]
        while todo:
            x, y = todo.pop()
            group.append((x, y))
            for a, b in around:
                if (x + a, y + b) in left:
                    left.discard((x + a, y + b))
                    todo.append((x + a, y + b))
        if len(group) > len(largest):
            largest = group
    n = len(largest)
    sx, sy = sum(x for x, _ in largest), sum(y for _, y in largest)
    return min(largest, key=lambda p: ((p[0] * n - sx) ** 2 + (p[1] * n - sy) ** 2, p[1], p[0]))


class TestWhereItLands:
    def test_exported(self):
        assert hextol.find_color is find_color

    def test_middle_of_a_solid_block(self):
        assert find_color(region_of(rect(4, 2, 9, 5), 20, 10), RED) == (8, 4)

    def test_not_found(self):
        assert find_color(grid("...", "..."), RED) is None

    def test_two_buttons_joined_by_a_line(self):
        points = rect(0, 0, 9, 9) | rect(30, 0, 9, 9) | rect(9, 4, 21, 1)
        assert find_color(region_of(points, 39, 9), RED) == (4, 4)

    def test_ignores_a_bigger_thin_border(self):
        border = rect(0, 0, 40, 40) - rect(1, 1, 38, 38)
        assert len(border) > 49
        assert find_color(region_of(border | rect(5, 5, 7, 7), 40, 40), RED) == (8, 8)

    @pytest.mark.parametrize("thickness", [0, 1, 2, 3])
    def test_ignores_a_border_up_to_three_pixels_thick(self, thickness):
        t = thickness
        border = rect(0, 0, 300, 150) - rect(t, t, 300 - 2 * t, 150 - 2 * t)
        button = rect(100, 59, 60, 24)
        assert find_color(region_of(border | button, 300, 150), RED) == (129, 70)

    @pytest.mark.parametrize("thickness", [2, 3])
    def test_finds_the_smallest_button_inside_a_border(self, thickness):
        t = thickness
        border = rect(0, 0, 60, 40) - rect(t, t, 60 - 2 * t, 40 - 2 * t)
        assert find_color(region_of(border | rect(20, 15, 4, 4), 60, 40), RED) == (21, 16)

    @pytest.mark.parametrize("size", [1, 2, 3, 4])
    def test_finds_a_tiny_target_on_its_own(self, size):
        target = rect(20, 15, size, size)
        assert find_color(region_of(target, 60, 40), RED) in target

    def test_ring_lands_on_the_ring(self):
        ring = rect(0, 0, 15, 15) - rect(4, 4, 7, 7)
        assert find_color(region_of(ring, 15, 15), RED) in ring

    def test_falls_back_to_a_line_then_a_single_pixel(self):
        assert find_color(grid(".....", "#####", "....."), RED) == (2, 1)
        assert find_color(grid("...", "..#"), RED) == (2, 1)

    def test_equal_sizes_go_to_the_top(self):
        points = rect(10, 0, 3, 3) | rect(0, 5, 3, 3)
        assert find_color(region_of(points, 13, 8), RED) == (11, 1)

    def test_agrees_with_the_reference_on_random_shapes(self):
        rng = random.Random(0)
        for _ in range(600):
            w, h = rng.randint(1, 18), rng.randint(1, 18)
            density = rng.choice((0.1, 0.3, 0.5, 0.7, 0.85, 1))
            points = {(x, y) for x in range(w) for y in range(h) if rng.random() < density}
            expected = reference(points) if points else None
            assert find_color(region_of(points, w, h), RED) == expected


class TestTolerance:
    @pytest.mark.parametrize("method", sorted(METHODS))
    def test_result_is_always_a_match(self, method):
        rng = random.Random(1)
        region = [[tuple(rng.randrange(256) for _ in range(3)) for _ in range(30)] for _ in range(30)]
        x, y = find_color(region, "#3B82F6", tolerance=15, method=method)
        assert is_match(region[y][x], "#3B82F6", tolerance=15, method=method)

    def test_hue_finds_a_dimmed_color(self):
        region = [["#101010", "#1D417B"]]
        assert find_color(region, "#3B82F6", tolerance=5) is None
        assert find_color(region, "#3B82F6", tolerance=5, method="hue") == (1, 0)


class TestInputs:
    def test_numpy_image(self):
        np = pytest.importorskip("numpy")
        image = np.zeros((10, 20, 4), dtype=np.uint8)
        image[2:7, 10:15, 0] = 255
        assert find_color(image, RED) == (12, 4)
        with pytest.raises(ValueError, match="H, W, 3"):
            find_color(image[0], RED)

    @pytest.mark.parametrize("mode", ["RGB", "RGBA"])
    def test_pil_image_without_deprecation_warnings(self, mode):
        Image = pytest.importorskip("PIL.Image")
        image = Image.new(mode, (20, 10))
        image.paste((255, 0, 0), (10, 2, 15, 7))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert find_color(image, RED) == (12, 4)
            assert is_match(image, RED, aggregate="any")

    def test_grayscale_image_rejected(self):
        Image = pytest.importorskip("PIL.Image")
        with pytest.raises(ValueError, match="RGB"):
            find_color(Image.new("L", (3, 3)), RED)

    @pytest.mark.parametrize("flat", [[RED, RED], [(255, 0, 0), (0, 0, 0)], RED, (255, 0, 0)])
    def test_flat_or_single_color_rejected(self, flat):
        with pytest.raises(ValueError, match="[Rr]egion"):
            find_color(flat, RED)

    def test_uneven_rows_rejected(self):
        with pytest.raises(ValueError, match="same length"):
            find_color([[RED, RED], [RED]], RED)

    @pytest.mark.parametrize("empty", [[], [[]]])
    def test_empty_rejected(self, empty):
        with pytest.raises(ValueError, match="empty"):
            find_color(empty, RED)

    def test_bad_settings_rejected(self):
        with pytest.raises(ValueError, match="tolerance"):
            find_color([[RED]], RED, tolerance=-1)
        with pytest.raises(ValueError, match="valid methods"):
            find_color([[RED]], RED, method="nope")
