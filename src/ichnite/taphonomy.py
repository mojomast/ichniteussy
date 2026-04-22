"""Taphonomic bias and trace preservation."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Set


@dataclass
class TaphonomyResult:
    """Taphonomic analysis result for a module."""

    module: str
    expected: int
    observed: int
    grade: str

    def to_dict(self) -> dict:
        return {
            "module": self.module,
            "expected": self.expected,
            "observed": self.observed,
            "grade": self.grade,
        }


def expected_trace_yield(source_path: Path) -> int:
    """Compute expected durable trace yield from code anatomy."""
    try:
        tree = ast.parse(source_path.read_text())
    except (SyntaxError, UnicodeDecodeError):
        return 0

    complexity = 0
    handlers = 0
    assertions = 0
    async_boundaries = 0

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity += len(list(ast.walk(node)))
        if isinstance(node, ast.ExceptHandler):
            handlers += 1
        if isinstance(node, ast.Assert):
            assertions += 1
        if isinstance(node, (ast.Await, ast.AsyncFor, ast.AsyncWith)):
            async_boundaries += 1

    return handlers * 2 + assertions + async_boundaries + complexity // 50


def observed_trace_yield(
    log_dir: Path, module_prefix: str, window_days: int = 30
) -> int:
    """Count distinct preserved trace events for a module."""
    observed: Set[int] = set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    if not log_dir.exists():
        return 0
    for logfile in log_dir.rglob("*.log"):
        try:
            mtime = datetime.fromtimestamp(
                logfile.stat().st_mtime, tz=timezone.utc
            )
        except (OSError, ValueError):
            continue
        if mtime < cutoff:
            continue
        try:
            for line in logfile.read_text().splitlines():
                if module_prefix in line:
                    observed.add(hash(line[:120]))
        except (OSError, UnicodeDecodeError):
            continue
    return len(observed)


def taphonomic_grade(expected: int, observed: int) -> str:
    """Grade A-F based on preservation ratio."""
    if expected == 0:
        return "N/A"
    ratio = observed / expected
    if ratio >= 0.8:
        return "A"
    elif ratio >= 0.5:
        return "B"
    elif ratio >= 0.3:
        return "C"
    elif ratio >= 0.1:
        return "D"
    else:
        return "F"


def ghost_traces(log_dir: Path, ticket_refs: Set[str]) -> List[str]:
    """Find ticket references in logs with no corresponding trace body."""
    ghosts: List[str] = []
    if not log_dir.exists():
        return ghosts
    for logfile in log_dir.rglob("*.log"):
        try:
            text = logfile.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        for ref in ticket_refs:
            if ref in text and text.count(ref) < 2:
                ghosts.append(ref)
    return ghosts


def module_taphonomy(
    source_path: Path, log_dir: Path, window_days: int = 30
) -> TaphonomyResult:
    """Compute taphonomic grade for a single module."""
    expected = expected_trace_yield(source_path)
    prefix = source_path.stem
    observed = observed_trace_yield(log_dir, prefix, window_days)
    grade = taphonomic_grade(expected, observed)
    return TaphonomyResult(
        module=str(source_path), expected=expected, observed=observed, grade=grade
    )


def repo_taphonomy(
    src_dir: Path, log_dir: Path, window_days: int = 30
) -> Dict[str, TaphonomyResult]:
    """Compute taphonomic grades for all Python modules in a source tree."""
    results: Dict[str, TaphonomyResult] = {}
    if not src_dir.exists():
        return results
    for pyfile in src_dir.rglob("*.py"):
        result = module_taphonomy(pyfile, log_dir, window_days)
        results[str(pyfile)] = result
    return results
