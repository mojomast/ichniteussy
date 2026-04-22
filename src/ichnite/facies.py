"""Ichnofacies zonation of module environments."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Set


@dataclass
class TraceAssemblage:
    """Trace assemblage metrics for a single module."""

    module: str
    log_density: int = 0
    error_morphotypes: Set[str] = field(default_factory=set)
    commits_30d: int = 0
    flaky_runs: int = 0
    review_comments: int = 0

    def to_dict(self) -> dict:
        return {
            "module": self.module,
            "log_density": self.log_density,
            "error_morphotypes": sorted(self.error_morphotypes),
            "commits_30d": self.commits_30d,
            "flaky_runs": self.flaky_runs,
            "review_comments": self.review_comments,
        }


def heuristic_source_match(line: str, root: Path) -> str | None:
    """Attribute a log line to the nearest source file by heuristic."""
    # Look for file paths in the line
    candidates = re.findall(r"[\w/]+\.py", line)
    if not candidates:
        return None
    # Take the first plausible file reference
    candidate = candidates[0]
    # Check if it exists under root
    full = root / candidate
    if full.exists():
        return str(full.relative_to(root))
    # Try matching just the basename to files under root
    basename = Path(candidate).name
    for pyfile in root.rglob("*.py"):
        if pyfile.name == basename:
            return str(pyfile.relative_to(root))
    return candidate


def classify_morphotype(line: str) -> str:
    """Classify a trace line into an ichnotaxon by morphology."""
    text = line.lower()
    if re.search(r"retry (\d+|again)|polling|attempt \d+ of \d+", text):
        return "Cruziana"
    if re.search(r"timeout|timed out|sleep|waiting for|idle", text):
        return "Rusophycus"
    if re.search(r"(connection|transaction|session) (opened|started|initiated)", text):
        return "Arenicolites"
    return "Indeterminate"


def extract_trace_assemblage(
    root: Path, log_dir: Path, git_log: List[dict]
) -> Dict[str, TraceAssemblage]:
    """Compute per-module trace-assemblage metrics."""
    metrics: Dict[str, TraceAssemblage] = defaultdict(
        lambda: TraceAssemblage(module="")
    )

    # Ensure all metrics get the correct module key
    def get_metric(mod: str) -> TraceAssemblage:
        if mod not in metrics:
            metrics[mod] = TraceAssemblage(module=mod)
        return metrics[mod]

    # Parse logs for error morphotypes
    if log_dir.exists():
        for logfile in log_dir.rglob("*.log"):
            for line in logfile.read_text().splitlines():
                if "ERROR" in line or "EXCEPTION" in line:
                    src = heuristic_source_match(line, root)
                    if src:
                        m = get_metric(src)
                        m.log_density += 1
                        m.error_morphotypes.add(classify_morphotype(line))

    # Parse git history for churn
    for entry in git_log:
        for f in entry.get("files", []):
            m = get_metric(f)
            m.commits_30d += 1

    return dict(metrics)


def ichnofacies_zonation(metrics: Dict[str, TraceAssemblage]) -> Dict[str, str]:
    """Assign ichnofacies based on assemblage thresholds."""
    facies: Dict[str, str] = {}
    for mod, m in metrics.items():
        ld = m.log_density
        churn = m.commits_30d
        morphs = len(m.error_morphotypes)
        if churn >= 10 and ld >= 5 and morphs <= 2:
            facies[mod] = "Skolithos"
        elif churn >= 4 and ld >= 2 and morphs >= 3:
            facies[mod] = "Cruziana"
        elif churn <= 2 and ld >= 1 and morphs >= 2:
            facies[mod] = "Zoophycos"
        elif churn <= 1 and ld <= 1:
            facies[mod] = "Nereites"
        else:
            facies[mod] = "Unclassified"
    return facies
