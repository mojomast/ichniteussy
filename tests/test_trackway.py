"""Tests for ichnite.trackway module."""

from ichnite.trackway import (
    TrackwayGait,
    _detect_limping,
    trackway_gait,
    herd_correlation,
    pack_hunting,
    herd_matrix,
)


class TestTrackwayGait:
    def test_all_pass(self):
        history = [True] * 10
        gait = trackway_gait(history)
        assert gait.footprints == 0
        assert gait.mean_stride == 0.0
        assert gait.limping is False

    def test_all_fail(self):
        history = [False] * 10
        gait = trackway_gait(history)
        assert gait.footprints == 10
        assert gait.mean_stride == 1.0

    def test_periodic(self):
        history = [True, False, True, False]
        gait = trackway_gait(history)
        assert gait.footprints == 2
        assert gait.mean_stride == 2.0

    def test_limping_true(self):
        history = [
            True, True, False,
            True, True, True, False,
            True, True, True, True, True, False,
            True, True, True, True, True, True, True, False,
        ]
        assert _detect_limping(history) is True

    def test_limping_false_short(self):
        history = [True, False, True, False]
        assert _detect_limping(history) is False

    def test_limping_false_uniform(self):
        groups = [([True] * 3 + [False]) for _ in range(6)]
        history = [x for g in groups for x in g]
        assert _detect_limping(history) is False

    def test_to_dict(self):
        gait = TrackwayGait(footprints=3, mean_stride=2.5, gait_periodicity=2, periodicity_strength=0.8, limping=False)
        d = gait.to_dict()
        assert d["footprints"] == 3
        assert d["mean_stride"] == 2.5


class TestHerdCorrelation:
    def test_identical(self):
        a = [False, False, True]
        b = [False, False, True]
        assert herd_correlation(a, b) == 1.0

    def test_disjoint(self):
        a = [False, True, True]
        b = [True, False, True]
        assert herd_correlation(a, b) == 0.0

    def test_empty(self):
        assert herd_correlation([], []) == 0.0

    def test_partial(self):
        a = [False, False, True, True]
        b = [False, True, False, True]
        # joint fails = 1 (index 0), total fails = 3
        assert herd_correlation(a, b) == 1 / 3


class TestPackHunting:
    def test_empty(self):
        assert pack_hunting([]) == []

    def test_no_cascade(self):
        runs = [["PASS a", "FAIL b"]]
        assert pack_hunting(runs) == []

    def test_cascade_found(self):
        runs = [
            ["PASS a", "FAIL predator", "FAIL prey"],
            ["PASS a", "FAIL predator", "FAIL prey"],
            ["PASS a", "FAIL predator", "FAIL prey"],
        ]
        result = pack_hunting(runs)
        assert ("predator", "prey") in result

    def test_threshold(self):
        runs = [
            ["FAIL a", "FAIL b"],
            ["FAIL a", "FAIL b"],
        ]
        assert pack_hunting(runs) == []

    def test_malformed(self):
        runs = [["FAIL"], ["FAIL"], ["FAIL"]]
        assert pack_hunting(runs) == []


class TestHerdMatrix:
    def test_symmetric(self):
        trackways = {
            "t1": [False, False, True],
            "t2": [False, True, True],
        }
        matrix = herd_matrix(trackways)
        assert matrix["t1"]["t2"] == matrix["t2"]["t1"]

    def test_empty(self):
        assert herd_matrix({}) == {}
