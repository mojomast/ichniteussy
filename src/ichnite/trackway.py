"""Trackway analysis for flaky tests and CI failures."""

from __future__ import annotations

from itertools import groupby
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional


@dataclass
class TrackwayGait:
    """Gait analysis results for a test pass/fail history."""

    footprints: int
    mean_stride: float
    gait_periodicity: int | None
    periodicity_strength: float
    limping: bool

    def to_dict(self) -> dict:
        return {
            "footprints": self.footprints,
            "mean_stride": self.mean_stride,
            "gait_periodicity": self.gait_periodicity,
            "periodicity_strength": self.periodicity_strength,
            "limping": self.limping,
        }


def _detect_limping(history: List[bool]) -> bool:
    """Limping = increasing gaps between failures with intermittent short gaps."""
    groups = [(k, len(list(g))) for k, g in groupby(history)]
    pass_streaks = [length for outcome, length in groups if outcome]
    if len(pass_streaks) < 4:
        return False
    mid = len(pass_streaks) // 2
    early = sum(pass_streaks[:mid]) / max(mid, 1)
    late = sum(pass_streaks[mid:]) / max(len(pass_streaks) - mid, 1)
    return late > early * 1.5


def trackway_gait(history: List[bool]) -> TrackwayGait:
    """Analyze pass/fail history as a locomotion trackway.

    True = pass (no print), False = fail (footprint).
    """
    n = len(history)
    fails = [i for i, h in enumerate(history) if not h]
    strides = [fails[i + 1] - fails[i] for i in range(len(fails) - 1)]

    max_lag = max(1, n // 2)
    autocorr: Dict[int, float] = {}
    for lag in range(1, max_lag + 1):
        matches = sum(
            1 for i in range(n - lag) if history[i] == history[i + lag]
        )
        autocorr[lag] = matches / (n - lag)

    best_lag = max(autocorr, key=autocorr.get) if autocorr else None
    best_score = autocorr.get(best_lag, 0.0)

    return TrackwayGait(
        footprints=len(fails),
        mean_stride=sum(strides) / len(strides) if strides else 0.0,
        gait_periodicity=best_lag,
        periodicity_strength=best_score,
        limping=_detect_limping(history),
    )


def herd_correlation(trackway_a: List[bool], trackway_b: List[bool]) -> float:
    """Measure herd behavior: how often two tests fail together."""
    n = min(len(trackway_a), len(trackway_b))
    if n == 0:
        return 0.0
    joint_fails = sum(
        1 for i in range(n) if not trackway_a[i] and not trackway_b[i]
    )
    total_fails = sum(
        1 for i in range(n) if not trackway_a[i] or not trackway_b[i]
    )
    return joint_fails / max(total_fails, 1)


def pack_hunting(ci_runs: List[List[str]]) -> List[Tuple[str, str]]:
    """Find cascade failures: test A fails immediately before test B in same run."""
    predation: Dict[Tuple[str, str], int] = defaultdict(int)
    for run in ci_runs:
        fail_order = [t for t in run if t.startswith("FAIL")]
        for i in range(len(fail_order) - 1):
            parts_pred = fail_order[i].split()
            parts_prey = fail_order[i + 1].split()
            if len(parts_pred) >= 2 and len(parts_prey) >= 2:
                predator = parts_pred[1]
                prey = parts_prey[1]
                predation[(predator, prey)] += 1
    return [(a, b) for (a, b), count in predation.items() if count >= 3]


def herd_matrix(trackways: Dict[str, List[bool]]) -> Dict[str, Dict[str, float]]:
    """Compute pairwise herd correlations for a set of trackways."""
    names = sorted(trackways.keys())
    matrix: Dict[str, Dict[str, float]] = {n: {} for n in names}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            corr = herd_correlation(trackways[a], trackways[b])
            matrix[a][b] = corr
            matrix[b][a] = corr
    return matrix
