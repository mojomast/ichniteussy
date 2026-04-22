"""Tests for ichnite.taphonomy module."""

from pathlib import Path
from datetime import datetime, timezone, timedelta
from ichnite.taphonomy import (
    TaphonomyResult,
    expected_trace_yield,
    observed_trace_yield,
    taphonomic_grade,
    ghost_traces,
    module_taphonomy,
    repo_taphonomy,
)


class TestTaphonomyResult:
    def test_to_dict(self):
        r = TaphonomyResult(module="a.py", expected=10, observed=5, grade="B")
        d = r.to_dict()
        assert d == {"module": "a.py", "expected": 10, "observed": 5, "grade": "B"}


class TestExpectedTraceYield:
    def test_empty_file(self, tmp_path: Path):
        f = tmp_path / "empty.py"
        f.write_text("")
        assert expected_trace_yield(f) == 0

    def test_function_only(self, tmp_path: Path):
        f = tmp_path / "mod.py"
        f.write_text("def foo():\n    pass\n")
        val = expected_trace_yield(f)
        assert val >= 0

    def test_with_assert(self, tmp_path: Path):
        f = tmp_path / "mod.py"
        f.write_text("assert True\n")
        assert expected_trace_yield(f) >= 1

    def test_syntax_error(self, tmp_path: Path):
        f = tmp_path / "bad.py"
        f.write_text("def foo(\n")
        assert expected_trace_yield(f) == 0


class TestObservedTraceYield:
    def test_no_log_dir(self, tmp_path: Path):
        assert observed_trace_yield(tmp_path / "nope", "mod") == 0

    def test_with_recent_log(self, tmp_path: Path):
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        log = log_dir / "app.log"
        log.write_text("ERROR mod: failure\n")
        assert observed_trace_yield(log_dir, "mod") == 1

    def test_ignores_old_log(self, tmp_path: Path):
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        log = log_dir / "app.log"
        log.write_text("ERROR mod: failure\n")
        old_time = datetime.now(timezone.utc) - timedelta(days=60)
        import os
        os.utime(log, (old_time.timestamp(), old_time.timestamp()))
        assert observed_trace_yield(log_dir, "mod") == 0


class TestTaphonomicGrade:
    def test_na(self):
        assert taphonomic_grade(0, 0) == "N/A"

    def test_a(self):
        assert taphonomic_grade(10, 8) == "A"

    def test_b(self):
        assert taphonomic_grade(10, 5) == "B"

    def test_c(self):
        assert taphonomic_grade(10, 3) == "C"

    def test_d(self):
        assert taphonomic_grade(10, 1) == "D"

    def test_f(self):
        assert taphonomic_grade(10, 0) == "F"


class TestGhostTraces:
    def test_empty(self, tmp_path: Path):
        assert ghost_traces(tmp_path, set()) == []

    def test_no_ghost(self, tmp_path: Path):
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        (log_dir / "a.log").write_text("TICKET-123 referenced twice TICKET-123\n")
        assert ghost_traces(log_dir, {"TICKET-123"}) == []

    def test_ghost_found(self, tmp_path: Path):
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        (log_dir / "a.log").write_text("TICKET-999\n")
        assert ghost_traces(log_dir, {"TICKET-999"}) == ["TICKET-999"]


class TestModuleTaphonomy:
    def test_basic(self, tmp_path: Path):
        src = tmp_path / "mod.py"
        src.write_text("def foo(): pass\n")
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        result = module_taphonomy(src, log_dir)
        assert result.module == str(src)
        assert result.grade in ("N/A", "F")


class TestRepoTaphonomy:
    def test_empty_src(self, tmp_path: Path):
        assert repo_taphonomy(tmp_path, tmp_path) == {}

    def test_finds_files(self, tmp_path: Path):
        src = tmp_path / "src"
        src.mkdir()
        (src / "a.py").write_text("pass\n")
        results = repo_taphonomy(src, tmp_path / "logs")
        assert len(results) == 1
