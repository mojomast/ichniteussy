"""Tests for ichnite.cli module."""

import json
from pathlib import Path
from ichnite.cli import (
    main,
    _parse_bool_history,
    _load_git_log,
    _load_ci_runs,
    _load_traces,
    _load_ticket_refs,
    _collect_files,
    _render,
    render_all,
    build_parser,
)


class TestParseBoolHistory:
    def test_pass_fail(self):
        assert _parse_bool_history("P,F,P,F") == [True, False, True, False]

    def test_variants(self):
        assert _parse_bool_history("PASS,FAIL,1,0,TRUE,FALSE") == [True, False, True, False, True, False]

    def test_empty(self):
        assert _parse_bool_history("") == []


class TestLoadGitLog:
    def test_valid(self, tmp_path: Path):
        f = tmp_path / "log.json"
        f.write_text('[{"files": ["a.py"]}]')
        assert _load_git_log(f) == [{"files": ["a.py"]}]

    def test_invalid(self, tmp_path: Path):
        f = tmp_path / "bad.json"
        f.write_text("not json")
        assert _load_git_log(f) == []

    def test_missing(self, tmp_path: Path):
        assert _load_git_log(tmp_path / "nope") == []


class TestLoadCiRuns:
    def test_valid(self, tmp_path: Path):
        f = tmp_path / "ci.json"
        f.write_text('[["FAIL a"]]')
        assert _load_ci_runs(f) == [["FAIL a"]]

    def test_invalid(self, tmp_path: Path):
        assert _load_ci_runs(tmp_path / "nope") == []


class TestLoadTraces:
    def test_valid(self, tmp_path: Path):
        f = tmp_path / "traces.json"
        f.write_text('[{"timestamp": "2024-01-01", "module": "a"}]')
        assert _load_traces(f) == [{"timestamp": "2024-01-01", "module": "a"}]


class TestLoadTicketRefs:
    def test_basic(self, tmp_path: Path):
        f = tmp_path / "tickets.txt"
        f.write_text("TICKET-1\nTICKET-2\n")
        assert _load_ticket_refs(f) == {"TICKET-1", "TICKET-2"}


class TestCollectFiles:
    def test_file(self, tmp_path: Path):
        f = tmp_path / "a.py"
        f.write_text("pass")
        assert _collect_files(f) == [str(f)]

    def test_directory(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("pass")
        (tmp_path / "b.py").write_text("pass")
        files = _collect_files(tmp_path)
        assert len(files) == 2


class TestRender:
    def test_json(self):
        assert _render({"a": 1}, "json") == '{\n  "a": 1\n}'

    def test_text(self):
        assert _render({"a": 1}, "text") == "a: 1"

    def test_list(self):
        assert _render([1, 2], "text") == "1\n2"


class TestRenderAll:
    def test_json_list(self):
        result = render_all([{"x": 1}, {"x": 2}], "json")
        data = json.loads(result)
        assert isinstance(data, list)
        assert len(data) == 2

    def test_text_list(self):
        result = render_all([{"x": 1}], "text")
        assert "x: 1" in result


class TestBuildParser:
    def test_parser_creation(self):
        parser = build_parser()
        assert parser is not None


class TestMainCommands:
    def test_no_command(self, capsys):
        assert main([]) == 0
        captured = capsys.readouterr()
        assert "usage:" in captured.out

    def test_facies(self, tmp_path: Path, capsys):
        src = tmp_path / "src"
        src.mkdir()
        (src / "mod.py").write_text("pass")
        assert main(["facies", str(src)]) == 0

    def test_taxonomy_file(self, tmp_path: Path, capsys):
        log = tmp_path / "app.log"
        log.write_text("Retry again\n")
        assert main(["taxonomy", str(log)]) == 0
        captured = capsys.readouterr()
        assert "Cruziana" in captured.out or "counts" in captured.out

    def test_trackway(self, capsys):
        assert main(["trackway", "--history", "P,F,P,F"]) == 0
        captured = capsys.readouterr()
        assert "footprints" in captured.out

    def test_herd(self, tmp_path: Path, capsys):
        ci = tmp_path / "ci.json"
        ci.write_text('[["FAIL a", "FAIL b"], ["FAIL a", "FAIL b"], ["FAIL a", "FAIL b"]]')
        assert main(["herd", "--ci-history", str(ci)]) == 0

    def test_bioturbation(self, tmp_path: Path, capsys):
        git = tmp_path / "git.json"
        git.write_text('[{"files": ["a.py"]}]')
        assert main(["bioturbation", "--git", str(git), "--layers", str(tmp_path)]) == 0

    def test_taphonomy(self, tmp_path: Path, capsys):
        src = tmp_path / "src"
        src.mkdir()
        (src / "mod.py").write_text("pass")
        assert main(["taphonomy", str(src)]) == 0

    def test_ghosts(self, tmp_path: Path, capsys):
        logs = tmp_path / "logs"
        logs.mkdir()
        (logs / "a.log").write_text("TICKET-123\n")
        tickets = tmp_path / "tickets.txt"
        tickets.write_text("TICKET-123\n")
        assert main(["ghosts", "--logs", str(logs), "--tickets", str(tickets)]) == 0
        captured = capsys.readouterr()
        assert "TICKET-123" in captured.out

    def test_tiering(self, tmp_path: Path, capsys):
        traces = tmp_path / "traces.json"
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        traces.write_text(f'[{{"timestamp": "{now}", "module": "a", "event": "x"}}]')
        assert main(["tiering", "--git", str(traces), "--src", str(tmp_path)]) == 0

    def test_report(self, tmp_path: Path, capsys):
        src = tmp_path / "src"
        src.mkdir()
        (src / "mod.py").write_text("pass")
        assert main(["report", "--src", str(src)]) == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "generated_at" in data

    def test_json_format(self, tmp_path: Path, capsys):
        log = tmp_path / "app.log"
        log.write_text("Retry\n")
        assert main(["--format", "json", "taxonomy", str(log)]) == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "counts" in data

    def test_invalid_trackway_empty(self, capsys):
        assert main(["trackway", "--history", ""]) == 1
