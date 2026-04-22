"""Tiering profiles and stratigraphic depth analysis."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List


@dataclass
class TieringProfile:
    """Depth-tier distribution for a module."""

    surface: float = 0.0
    shallow: float = 0.0
    deep: float = 0.0
    abyssal: float = 0.0

    def to_dict(self) -> dict:
        return {
            "surface": self.surface,
            "shallow": self.shallow,
            "deep": self.deep,
            "abyssal": self.abyssal,
        }


def tiering_profile(traces: List[dict]) -> TieringProfile:
    """
    traces: list of {"timestamp": datetime, "module": str, "event": str}
    Returns fractional distribution across tiers.
    """
    now = datetime.now(timezone.utc)
    bins = {"surface": 0, "shallow": 0, "deep": 0, "abyssal": 0}

    for trace in traces:
        ts = trace.get("timestamp")
        if not isinstance(ts, datetime):
            continue
        # Ensure both are timezone-aware for comparison
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        age = (now - ts).days
        if age <= 7:
            bins["surface"] += 1
        elif age <= 30:
            bins["shallow"] += 1
        elif age <= 365:
            bins["deep"] += 1
        else:
            bins["abyssal"] += 1

    total = sum(bins.values())
    if total == 0:
        return TieringProfile()
    return TieringProfile(
        surface=bins["surface"] / total,
        shallow=bins["shallow"] / total,
        deep=bins["deep"] / total,
        abyssal=bins["abyssal"] / total,
    )


def ecological_interpretation(profile: TieringProfile) -> str:
    """Interpret tiering profile as ecological state."""
    s = profile.surface
    d = profile.deep
    a = profile.abyssal

    if s > 0.8:
        return "Opportunistic colonization — high fragility risk"
    elif a > 0.7:
        return "Relict community — likely abandoned or frozen"
    elif s > 0.3 and d > 0.3:
        return "Mature ecosystem — continuous habitation"
    elif s < 0.1 and d < 0.1:
        return "Ecological desert — no recent behavioral traces"
    else:
        return "Transitional community — monitor for regime shift"


def stratigraphic_column(
    modules: List[str], traces: List[dict]
) -> Dict[str, TieringProfile]:
    """Build a per-module tiering column for the entire codebase."""
    column: Dict[str, List[dict]] = defaultdict(list)
    for t in traces:
        mod = t.get("module")
        if mod:
            column[mod].append(t)
    return {mod: tiering_profile(column[mod]) for mod in modules}
