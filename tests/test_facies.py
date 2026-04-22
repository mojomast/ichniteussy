"""Tests for ichnite.facies module."""

from pathlib import Path
from ichnite.facies import (
    TraceAssemblage,
    heuristic_source_match,
    classify_morphotype,
    extract_trace_assemblage,
    ichnofacies_zonation,
)


class TestTraceAssemblage:
    def test_default_values(self):
        ta = TraceAssemblage(module="foo.py")
        assert ta.log_density == 0
        assert ta.error_morphotypes == set()
        assert ta.commits_30d == 0
        assert ta.flaky_runs == 0
        assert ta.review_comments == 0

    def test_to_dict(self):
        ta = TraceAssemblage(module="foo.py", log_density=3)
        ta.error_morphotypes.add("Cruziana")
        d = ta.to_dict()
        assert d["module"] == "foo.py"
        assert d["log_density"] == 3
        assert d["error_morphotypes"] == ["Cruziana"]


class TestHeuristicSourceMatch:
    def test_no_match(self, tmp_path: Path):
        assert heuristic_source_match("no file here", tmp_path) is None

    def test_match_existing_file(self, tmp_path: Path):
        (tmp_path / "bar.py").write_text("pass")
        result = heuristic_source_match("ERROR in bar.py line 1", tmp_path)
        assert result == "bar.py"

    def test_match_by_basename(self, tmp_path: Path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "baz.py").write_text("pass")
        result = heuristic_source_match("ERROR in baz.py line 1", tmp_path)
        assert result == "sub/baz.py"

    def test_match_path_format(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("pass")
        result = heuristic_source_match("src/a.py failed", tmp_path)
        assert result == "a.py"


class TestClassifyMorphotype:
    def test_cruziana_retry(self):
        assert classify_morphotype("retry 3 of 5") == "Cruziana"
        assert classify_morphotype("polling endpoint") == "Cruziana"

    def test_rusophycus_timeout(self):
        assert classify_morphotype("connection timeout") == "Rusophycus"
        assert classify_morphotype("sleep 10s") == "Rusophycus"

    def test_arenicolites(self):
        assert classify_morphotype("session started") == "Arenicolites"
        assert classify_morphotype("transaction initiated") == "Arenicolites"

    def test_indeterminate(self):
        assert classify_morphotype("INFO: everything fine") == "Indeterminate"


class TestExtractTraceAssemblage:
    def test_empty(self, tmp_path: Path):
        root = tmp_path / "src"
        root.mkdir()
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        result = extract_trace_assemblage(root, log_dir, [])
        assert result == {}

    def test_git_log_only(self, tmp_path: Path):
        root = tmp_path / "src"
        root.mkdir()
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        git_log = [{"files": ["a.py", "b.py"]}, {"files": ["a.py"]}]
        result = extract_trace_assemblage(root, log_dir, git_log)
        assert result["a.py"].commits_30d == 2
        assert result["b.py"].commits_30d == 1

    def test_log_parsing(self, tmp_path: Path):
        root = tmp_path / "src"
        root.mkdir()
        (root / "mod.py").write_text("pass")
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        (log_dir / "app.log").write_text("ERROR in mod.py: something\n")
        result = extract_trace_assemblage(root, log_dir, [])
        assert result["mod.py"].log_density == 1


class TestIchnofaciesZonation:
    def test_skolithos(self):
        m = {"mod": TraceAssemblage(module="mod", log_density=6, commits_30d=12)}
        m["mod"].error_morphotypes.add("A")
        assert ichnofacies_zonation(m)["mod"] == "Skolithos"

    def test_cruziana(self):
        m = {"mod": TraceAssemblage(module="mod", log_density=3, commits_30d=5)}
        m["mod"].error_morphotypes.update(["A", "B", "C"])
        assert ichnofacies_zonation(m)["mod"] == "Cruziana"

    def test_zoophycos(self):
        m = {"mod": TraceAssemblage(module="mod", log_density=2, commits_30d=1)}
        m["mod"].error_morphotypes.update(["A", "B"])
        assert ichnofacies_zonation(m)["mod"] == "Zoophycos"

    def test_nereites(self):
        m = {"mod": TraceAssemblage(module="mod", log_density=1, commits_30d=1)}
        assert ichnofacies_zonation(m)["mod"] == "Nereites"

    def test_unclassified(self):
        m = {"mod": TraceAssemblage(module="mod", log_density=3, commits_30d=3)}
        m["mod"].error_morphotypes.add("A")
        assert ichnofacies_zonation(m)["mod"] == "Unclassified"
