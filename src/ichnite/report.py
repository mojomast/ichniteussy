"""Full paleoichnological report generation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from ichnite.facies import extract_trace_assemblage, ichnofacies_zonation
from ichnite.taxonomy import ichnotaxonomy_survey
from ichnite.taphonomy import repo_taphonomy
from ichnite.bioturbation import repo_bioturbation_profile
from ichnite.tiering import stratigraphic_column, ecological_interpretation


@dataclass
class PaleoReport:
    """Complete paleoichnological report for a codebase."""

    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    facies: Dict[str, str] = field(default_factory=dict)
    taxonomy: Dict[str, Any] = field(default_factory=dict)
    taphonomy: Dict[str, Any] = field(default_factory=dict)
    bioturbation: Dict[str, Any] = field(default_factory=dict)
    tiering: Dict[str, Any] = field(default_factory=dict)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "generated_at": self.generated_at,
            "facies": self.facies,
            "taxonomy": self.taxonomy,
            "taphonomy": self.taphonomy,
            "bioturbation": self.bioturbation,
            "tiering": self.tiering,
            "summary": self.summary,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


def generate_report(
    src_dir: Path,
    log_dir: Path,
    git_log: List[dict],
    all_files: List[str],
    traces: List[dict],
) -> PaleoReport:
    """Generate a full paleoichnological report."""
    report = PaleoReport()

    # Facies
    assemblages = extract_trace_assemblage(src_dir, log_dir, git_log)
    report.facies = ichnofacies_zonation(assemblages)

    # Taxonomy
    if log_dir.exists():
        census = ichnotaxonomy_survey(log_dir)
        report.taxonomy = census.to_dict()

    # Taphonomy
    taph_results = repo_taphonomy(src_dir, log_dir)
    report.taphonomy = {
        "modules": {k: v.to_dict() for k, v in taph_results.items()},
        "grade_distribution": _grade_distribution(taph_results),
    }

    # Bioturbation
    bio = repo_bioturbation_profile(git_log, all_files)
    report.bioturbation = bio.to_dict()

    # Tiering
    tiering = stratigraphic_column(all_files, traces)
    report.tiering = {
        "profiles": {k: v.to_dict() for k, v in tiering.items()},
        "interpretations": {
            k: ecological_interpretation(v) for k, v in tiering.items()
        },
    }

    report.summary = {
        "modules_analyzed": len(all_files),
        "dominant_facies": _dominant_value(report.facies),
        "dominant_taxon": report.taxonomy.get("dominant"),
        "mean_bioturbation": _mean_bio(bio),
    }

    return report


def _grade_distribution(results: Dict[str, Any]) -> Dict[str, int]:
    dist: Dict[str, int] = {}
    for r in results.values():
        g = r.grade
        dist[g] = dist.get(g, 0) + 1
    return dist


def _dominant_value(mapping: Dict[str, str]) -> str | None:
    if not mapping:
        return None
    counts: Dict[str, int] = {}
    for v in mapping.values():
        counts[v] = counts.get(v, 0) + 1
    return max(counts, key=counts.get)


def _mean_bio(bio: Any) -> float:
    if not bio.indices:
        return 0.0
    return sum(bio.indices.values()) / len(bio.indices)
