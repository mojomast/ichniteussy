"""Bioturbation index from git history."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class BioturbationProfile:
    """Bioturbation profile for a repository."""

    indices: Dict[str, int] = field(default_factory=dict)
    histogram: Dict[int, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"indices": self.indices, "histogram": self.histogram}


def assign_stratigraphic_layers(files: List[str]) -> Dict[str, str]:
    """Map file paths to stratigraphic layers (heuristic by top directory)."""
    layers: Dict[str, str] = {}
    for f in files:
        parts = f.strip("/").split("/")
        layers[f] = parts[0] if parts else "unknown"
    return layers


def bioturbation_index(file: str, commits: List[dict], layers: Dict[str, str]) -> int:
    """Compute ichnofabric index 1–5 for a single file."""
    home_layer = layers.get(file, "unknown")
    touched_layers = Counter()
    total_commits = 0

    for commit in commits:
        files = commit.get("files", [])
        if file in files:
            total_commits += 1
            for f in files:
                touched_layers[layers.get(f, "unknown")] += 1

    if total_commits == 0:
        return 1  # undisturbed, no activity

    total_touches = sum(touched_layers.values())
    home_dominance = touched_layers[home_layer] / total_touches if total_touches else 0
    layer_richness = len([l for l, c in touched_layers.items() if c > 2])

    if home_dominance >= 0.9 and layer_richness <= 1:
        return 1
    elif home_dominance >= 0.7 and layer_richness <= 2:
        return 2
    elif home_dominance >= 0.5 and layer_richness <= 3:
        return 3
    elif home_dominance >= 0.3:
        return 4
    else:
        return 5


def repo_bioturbation_profile(
    commits: List[dict], all_files: List[str]
) -> BioturbationProfile:
    """Global bioturbation histogram for the repository."""
    layers = assign_stratigraphic_layers(all_files)
    indices = {f: bioturbation_index(f, commits, layers) for f in all_files}
    histogram = dict(Counter(indices.values()))
    return BioturbationProfile(indices=indices, histogram=histogram)
