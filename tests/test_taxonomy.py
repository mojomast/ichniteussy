"""Tests for ichnite.taxonomy module."""

from pathlib import Path
from ichnite.taxonomy import (
    IchnotaxonCensus,
    classify_morphotype,
    ichnotaxonomy_survey,
)


class TestIchnotaxonCensus:
    def test_default_total(self):
        c = IchnotaxonCensus()
        assert c.total() == 0
        assert c.dominant() is None

    def test_total_and_dominant(self):
        c = IchnotaxonCensus(counts={"Cruziana": 5, "Skolithos": 3})
        assert c.total() == 8
        assert c.dominant() == "Cruziana"

    def test_to_dict(self):
        c = IchnotaxonCensus(counts={"A": 1})
        d = c.to_dict()
        assert d["total"] == 1
        assert d["dominant"] == "A"


class TestClassifyMorphotype:
    def test_cruziana(self):
        assert classify_morphotype("Retry again after failure") == "Cruziana"
        assert classify_morphotype("Attempt 2 of 5") == "Cruziana"

    def test_rusophycus(self):
        assert classify_morphotype("Connection timed out") == "Rusophycus"
        assert classify_morphotype("sleeping for 1s") == "Rusophycus"

    def test_arenicolites(self):
        assert classify_morphotype("connection opened") == "Arenicolites"

    def test_skolithos_deep_stack(self):
        frames = ["f"] * 20
        assert classify_morphotype("deep recursion", frames) == "Skolithos"

    def test_skolithos_unique_frames_high(self):
        frames = [f"f{i}" for i in range(20)]
        assert classify_morphotype("deep recursion", frames) == "Skolithos"

    def test_thalassinoides(self):
        frames = [f"f{i}" for i in range(20)]
        assert classify_morphotype("caused by wrapped by", frames) == "Thalassinoides"

    def test_no_stack(self):
        assert classify_morphotype("random error") == "Indeterminate"

    def test_short_stack(self):
        frames = ["f"] * 5
        assert classify_morphotype("error", frames) == "Indeterminate"


class TestIchnotaxonomySurvey:
    def test_empty_directory(self, tmp_path: Path):
        result = ichnotaxonomy_survey(tmp_path)
        assert result.total() == 0

    def test_single_file(self, tmp_path: Path):
        log = tmp_path / "app.log"
        log.write_text("Retry again\nTimeout occurred\n")
        result = ichnotaxonomy_survey(log)
        assert result.counts.get("Cruziana") == 1
        assert result.counts.get("Rusophycus") == 1

    def test_recursive(self, tmp_path: Path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "a.log").write_text("Retry again\n")
        result = ichnotaxonomy_survey(tmp_path)
        assert result.counts.get("Cruziana") == 1

    def test_missing_path(self, tmp_path: Path):
        result = ichnotaxonomy_survey(tmp_path / "nope")
        assert result.total() == 0
