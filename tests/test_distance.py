import math

import pytest

from hextol.distance import METHODS, channel, euclidean, get_method, hue, weighted

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


class TestNormalizationContract:
    """Every method shares the 0-100 scale: identity -> 0, black vs white -> 100."""

    @pytest.mark.parametrize("name", sorted(METHODS))
    def test_identity_is_zero(self, name):
        assert METHODS[name]((59, 130, 246), (59, 130, 246)) == 0

    @pytest.mark.parametrize("name", sorted(METHODS))
    def test_black_vs_white_is_100(self, name):
        assert METHODS[name](BLACK, WHITE) == pytest.approx(100)

    @pytest.mark.parametrize("name", sorted(METHODS))
    def test_symmetry(self, name):
        a, b = (10, 200, 30), (200, 10, 130)
        assert METHODS[name](a, b) == pytest.approx(METHODS[name](b, a))

    @pytest.mark.parametrize("name", sorted(METHODS))
    def test_range(self, name):
        pairs = [((0, 0, 255), (255, 255, 0)), ((1, 2, 3), (4, 5, 6)), ((255, 0, 0), (0, 255, 255))]
        for a, b in pairs:
            assert 0 <= METHODS[name](a, b) <= 100 + 1e-9

    def test_comparable_magnitudes_across_methods(self):
        """The same pair lands in the same ballpark under every RGB method."""
        a, b = (59, 130, 246), (100, 160, 200)
        values = [METHODS[name](a, b) for name in METHODS if name != "hue"]
        assert max(values) - min(values) < 15


class TestKnownValues:
    def test_channel_raw_is_max_abs_diff(self):
        assert channel.raw((10, 20, 30), (10, 25, 90)) == 60

    def test_euclidean_raw(self):
        assert euclidean.raw(BLACK, WHITE) == pytest.approx(math.sqrt(3) * 255)
        assert euclidean.raw((0, 0, 0), (3, 4, 0)) == 5

    def test_weighted_raw_black_white(self):
        assert weighted.raw(BLACK, WHITE) == pytest.approx(255 * math.sqrt(8 + 255 / 256))

    def test_raw_and_normalized_are_proportional(self):
        a, b = (59, 130, 246), (200, 10, 130)
        for fn in METHODS.values():
            assert fn(a, b) == pytest.approx(fn.raw(a, b) / fn.max_raw * 100)


class TestHue:
    BLUE = (59, 130, 246)

    def test_known_angles(self):
        assert hue.raw((255, 0, 0), (0, 255, 0)) == pytest.approx(120)
        assert hue.raw((255, 0, 0), (0, 255, 255)) == pytest.approx(180)

    def test_takes_the_short_way_around_the_wheel(self):
        # hues of about 356 and 4 degrees, either side of red
        assert hue.raw((255, 0, 17), (255, 17, 0)) == pytest.approx(8)

    def test_dimmed_color_is_closer_than_a_different_hue(self):
        dimmed, purple = (29, 65, 123), (130, 59, 246)
        assert hue(self.BLUE, dimmed) < 1
        assert hue(self.BLUE, purple) > 20
        assert euclidean(self.BLUE, dimmed) > euclidean(self.BLUE, purple)  # why hue exists

    @pytest.mark.parametrize("gray", [BLACK, WHITE, (128, 128, 128), (128, 130, 126)])
    def test_gray_never_matches_a_color(self, gray):
        assert hue(gray, self.BLUE) == 100
        assert hue(self.BLUE, gray) == 100

    def test_grays_compare_by_lightness(self):
        assert hue((100, 100, 100), (102, 100, 98)) == 0
        assert hue(BLACK, (51, 51, 51)) == pytest.approx(20)

    def test_gray_cutoff(self):
        assert hue((115, 100, 100), (255, 0, 0)) == 100
        assert hue((116, 100, 100), (255, 0, 0)) == 0


class TestGetMethod:
    def test_lookup(self):
        assert get_method("euclidean") is euclidean

    def test_raw_lookup(self):
        assert get_method("euclidean", raw=True) is euclidean.raw

    def test_unknown_lists_valid_names(self):
        with pytest.raises(ValueError, match="channel, euclidean, hue, weighted"):
            get_method("euclidian")
