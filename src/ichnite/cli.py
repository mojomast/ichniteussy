"""CLI interface for Ichnite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

from ichnite.facies import extract_trace_assemblage, ichnofacies_zonation
from ichnite.taxonomy import ichnotaxonomy_survey
from ichnite.trackway import trackway_gait, herd_matrix, pack_hunting
from ichnite.bioturbation import repo_bioturbation_profile
from ichnite.taphonomy import repo_taphonomy, ghost_traces
from ichnite.tiering import stratigraphic_column, ecological_interpretation
from ichnite.report import generate_report


def _parse_bool_history(text: str) -> List[bool]:
    """Parse a string like P,P,F,P into bool list."""
    result: List[bool] = []
    for item in text.split(","):
        item = item.strip().upper()
        if item in ("P", "PASS", "1", "TRUE"):
            result.append(True)
        elif item in ("F", "FAIL", "0", "FALSE"):
            result.append(False)
    return result


def _load_git_log(path: Path) -> List[dict]:
    """Load git log from JSON file or return empty list."""
    if path.exists() and path.is_file():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _load_ci_runs(path: Path) -> List[List[str]]:
    """Load CI runs from JSON file."""
    if path.exists() and path.is_file():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _load_traces(path: Path) -> List[dict]:
    """Load trace list from JSON file."""
    if path.exists() and path.is_file():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _load_ticket_refs(path: Path) -> set:
    """Load ticket references from a text file."""
    if path.exists() and path.is_file():
        return {line.strip() for line in path.read_text().splitlines() if line.strip()}
    return set()


def _collect_files(src: Path) -> List[str]:
    """Collect file paths from a file or directory."""
    if src.is_file():
        return [str(src)]
    return [str(p) for p in src.rglob("*") if p.is_file()]


def _render(data: Any, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2)
    # Default text rendering
    if isinstance(data, dict):
        lines: List[str] = []
        for k, v in data.items():
            lines.append(f"{k}: {v}")
        return "\n".join(lines)
    if isinstance(data, list):
        return "\n".join(str(x) for x in data)
    return str(data)


def render_all(results: List[Any], fmt: str) -> str:
    """Render a list of results. JSON returns a single array."""
    if fmt == "json":
        serializable: List[Any] = []
        for r in results:
            if hasattr(r, "to_dict"):
                serializable.append(r.to_dict())
            elif hasattr(r, "__dict__"):
                serializable.append(r.__dict__)
            else:
                serializable.append(r)
        return json.dumps(serializable, indent=2)
    lines: List[str] = []
    for r in results:
        if hasattr(r, "to_dict"):
            lines.append(_render(r.to_dict(), fmt))
        elif hasattr(r, "__dict__"):
            lines.append(_render(r.__dict__, fmt))
        else:
            lines.append(_render(r, fmt))
        lines.append("")
    return "\n".join(lines)


def cmd_facies(args: argparse.Namespace) -> int:
    root = Path(args.src)
    log_dir = Path(getattr(args, "logs", "logs"))
    git_path = Path(getattr(args, "git", "git_log.json"))
    git_log = _load_git_log(git_path)
    metrics = extract_trace_assemblage(root, log_dir, git_log)
    facies = ichnofacies_zonation(metrics)
    print(_render(facies, args.format))
    return 0


def cmd_taxonomy(args: argparse.Namespace) -> int:
    log_path = Path(args.logs)
    census = ichnotaxonomy_survey(log_path)
    print(_render(census.to_dict(), args.format))
    return 0


def cmd_trackway(args: argparse.Namespace) -> int:
    history = _parse_bool_history(args.history)
    if not history:
        print("error: empty history", file=sys.stderr)
        return 1
    gait = trackway_gait(history)
    print(_render(gait.to_dict(), args.format))
    return 0


def cmd_herd(args: argparse.Namespace) -> int:
    ci_path = Path(args.ci_history)
    ci_runs = _load_ci_runs(ci_path)
    pairs = pack_hunting(ci_runs)
    print(_render(pairs, args.format))
    return 0


def cmd_bioturbation(args: argparse.Namespace) -> int:
    git_path = Path(getattr(args, "git", "git_log.json"))
    layers_path = Path(getattr(args, "layers", "."))
    git_log = _load_git_log(git_path)
    all_files = _collect_files(layers_path)
    profile = repo_bioturbation_profile(git_log, all_files)
    print(_render(profile.to_dict(), args.format))
    return 0


def cmd_taphonomy(args: argparse.Namespace) -> int:
    src_dir = Path(args.src)
    log_dir = Path(getattr(args, "logs", "logs"))
    results = repo_taphonomy(src_dir, log_dir)
    data = {k: v.to_dict() for k, v in results.items()}
    print(_render(data, args.format))
    return 0


def cmd_ghosts(args: argparse.Namespace) -> int:
    log_dir = Path(args.logs)
    tickets_path = Path(args.tickets)
    refs = _load_ticket_refs(tickets_path)
    ghosts = ghost_traces(log_dir, refs)
    print(_render(ghosts, args.format))
    return 0


def cmd_tiering(args: argparse.Namespace) -> int:
    git_path = Path(getattr(args, "git", "git_log.json"))
    log_dir = Path(getattr(args, "logs", "logs"))
    traces = _load_traces(log_dir)
    # Also try loading from git_path if it looks like traces
    if not traces and git_path.exists():
        try:
            data = json.loads(git_path.read_text())
            if isinstance(data, list) and data and "timestamp" in data[0]:
                traces = data
        except (json.JSONDecodeError, OSError):
            pass
    all_files = _collect_files(Path(getattr(args, "src", ".")))
    column = stratigraphic_column(all_files, traces)
    out: Dict[str, Any] = {}
    for mod, prof in column.items():
        out[mod] = {
            "profile": prof.to_dict(),
            "interpretation": ecological_interpretation(prof),
        }
    print(_render(out, args.format))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    src_dir = Path(getattr(args, "src", "."))
    log_dir = Path(getattr(args, "logs", "logs"))
    git_path = Path(getattr(args, "git", "git_log.json"))
    git_log = _load_git_log(git_path)
    all_files = _collect_files(src_dir)
    traces = _load_traces(log_dir)
    report = generate_report(src_dir, log_dir, git_log, all_files, traces)
    print(report.to_json())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ichnite",
        description="Ichnite — Ichnology for Code Trace Fossil Analysis",
    )
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="Output format"
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # facies
    p_facies = sub.add_parser("facies", help="Ichnofacies zonation of modules")
    p_facies.add_argument("src", nargs="?", default=".", help="Source root")
    p_facies.add_argument("--logs", default="logs", help="Log directory")
    p_facies.add_argument("--git", default="git_log.json", help="Git log JSON file")

    # taxonomy
    p_tax = sub.add_parser("taxonomy", help="Census of ichnotaxa in logs")
    p_tax.add_argument("logs", nargs="?", default="logs", help="Log file or directory")

    # trackway
    p_track = sub.add_parser("trackway", help="Trackway analysis for a flaky test")
    p_track.add_argument("--history", required=True, help="Pass/fail history as P,F,P,...")

    # herd
    p_herd = sub.add_parser("herd", help="Detect herd behavior across tests")
    p_herd.add_argument("--ci-history", required=True, help="CI runs JSON file")

    # bioturbation
    p_bio = sub.add_parser("bioturbation", help="Compute bioturbation index per file")
    p_bio.add_argument("--git", default="git_log.json", help="Git log JSON file")
    p_bio.add_argument("--layers", default=".", help="Source layers root")

    # taphonomy
    p_taph = sub.add_parser("taphonomy", help="Grade trace preservation A-F")
    p_taph.add_argument("src", nargs="?", default=".", help="Source root")
    p_taph.add_argument("--logs", default="logs", help="Log directory")

    # ghosts
    p_ghost = sub.add_parser("ghosts", help="Find ghost trace references")
    p_ghost.add_argument("--logs", required=True, help="Log directory")
    p_ghost.add_argument("--tickets", required=True, help="Ticket references file")

    # tiering
    p_tier = sub.add_parser("tiering", help="Build stratigraphic tiering profiles")
    p_tier.add_argument("--git", default="git_log.json", help="Git log or traces JSON")
    p_tier.add_argument("--logs", default="logs", help="Log directory (for traces)")
    p_tier.add_argument("--src", default=".", help="Source root")

    # report
    p_rep = sub.add_parser("report", help="Full paleoichnological report")
    p_rep.add_argument("--src", default=".", help="Source root")
    p_rep.add_argument("--logs", default="logs", help="Log directory")
    p_rep.add_argument("--git", default="git_log.json", help="Git log JSON file")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = getattr(args, "command", None)
    if command is None:
        parser.print_help()
        return 0
    handler = globals().get(f"cmd_{command}")
    if handler is None:
        parser.print_help()
        return 0
    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
