"""Tests for ichnite.tiering module."""

from datetime import datetime, timezone, timedelta
from ichnite.tiering import (
    TieringProfile,
    tiering_profile,
    ecological_interpretation,
    stratigraphic_column,
)


class TestTieringProfile:
    def test_defaults(self):
        p = TieringProfile()
        assert p.surface == 0.0
        assert p.shallow == 0.0
        assert p.deep == 0.0
        assert p.abyssal == 0.0

    def test_to_dict(self):
        p = TieringProfile(surface=0.5, shallow=0.3, deep=0.2, abyssal=0.0)
        d = p.to_dict()
        assert d == {"surface": 0.5, "shallow": 0.3, "deep": 0.2, "abyssal": 0.0}


class TestTieringProfileComputation:
    def test_empty(self):
        assert tiering_profile([]) == TieringProfile()

    def test_surface_only(self):
        now = datetime.now(timezone.utc)
        traces = [
            {"timestamp": now - timedelta(days=1), "module": "a", "event": "x"},
            {"timestamp": now - timedelta(days=3), "module": "a", "event": "y"},
        ]
        p = tiering_profile(traces)
        assert p.surface == 1.0
        assert p.shallow == 0.0

    def test_naive_timestamp(self):
        now = datetime.now(timezone.utc)
        naive = now.replace(tzinfo=None)
        traces = [{"timestamp": naive - timedelta(days=1), "module": "a", "event": "x"}]
        p = tiering_profile(traces)
        assert p.surface == 1.0

    def test_mixed(self):
        now = datetime.now(timezone.utc)
        traces = [
            {"timestamp": now - timedelta(days=1), "module": "a", "event": "x"},
            {"timestamp": now - timedelta(days=15), "module": "a", "event": "y"},
            {"timestamp": now - timedelta(days=100), "module": "a", "event": "z"},
            {"timestamp": now - timedelta(days=400), "module": "a", "event": "w"},
        ]
        p = tiering_profile(traces)
        assert p.surface == 0.25
        assert p.shallow == 0.25
        assert p.deep == 0.25
        assert p.abyssal == 0.25


class TestEcologicalInterpretation:
    def test_opportunistic(self):
        p = TieringProfile(surface=0.9)
        assert "Opportunistic" in ecological_interpretation(p)

    def test_relict(self):
        p = TieringProfile(abyssal=0.8)
        assert "Relict" in ecological_interpretation(p)

    def test_mature(self):
        p = TieringProfile(surface=0.4, deep=0.4)
        assert "Mature" in ecological_interpretation(p)

    def test_desert(self):
        p = TieringProfile(surface=0.05, deep=0.05, shallow=0.05, abyssal=0.5)
        assert "desert" in ecological_interpretation(p)

    def test_transitional(self):
        p = TieringProfile(surface=0.2, shallow=0.3, deep=0.2, abyssal=0.3)
        assert "Transitional" in ecological_interpretation(p)


class TestStratigraphicColumn:
    def test_empty_modules(self):
        assert stratigraphic_column([], []) == {}

    def test_single_module(self):
        now = datetime.now(timezone.utc)
        traces = [
            {"timestamp": now - timedelta(days=1), "module": "a", "event": "x"},
        ]
        col = stratigraphic_column(["a"], traces)
        assert "a" in col
        assert col["a"].surface == 1.0

    def test_missing_module(self):
        now = datetime.now(timezone.utc)
        traces = [
            {"timestamp": now - timedelta(days=1), "module": "a", "event": "x"},
        ]
        col = stratigraphic_column(["a", "b"], traces)
        assert "b" in col
        assert col["b"] == TieringProfile()
