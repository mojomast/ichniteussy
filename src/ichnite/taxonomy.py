"""Ichnotaxonomy of log and failure morphotypes."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class IchnotaxonCensus:
    """Census of ichnotaxa across a log corpus."""

    counts: Dict[str, int] = field(default_factory=dict)

    def total(self) -> int:
        return sum(self.counts.values())

    def dominant(self) -> str | None:
        if not self.counts:
            return None
        return max(self.counts, key=self.counts.get)

    def to_dict(self) -> dict:
        return {"counts": self.counts, "total": self.total(), "dominant": self.dominant()}


def classify_morphotype(log_line: str, stack_frames: Optional[List[str]] = None) -> str:
    """Classify a trace into an ichnotaxon by morphology."""
    text = log_line.lower()

    # Horizontal grazing: repeated retry/poll patterns
    if re.search(r"retry (\d+|again)|polling|attempt \d+ of \d+", text):
        return "Cruziana"

    # Resting trace: timeout, sleep, wait
    if re.search(r"timeout|timed out|sleep|waiting for|idle", text):
        return "Rusophycus"

    # U-shaped dwelling: paired open/close with gap potential
    if re.search(r"(connection|transaction|session) (opened|started|initiated)", text):
        return "Arenicolites"

    if stack_frames and len(stack_frames) > 15:
        unique_frames = len(set(stack_frames))
        if unique_frames < len(stack_frames) * 0.6:
            return "Skolithos"  # repetitive deep recursion
        if "caused by" in text or "wrapped by" in text:
            return "Thalassinoides"
        return "Skolithos"

    return "Indeterminate"


def ichnotaxonomy_survey(log_path: Path) -> IchnotaxonCensus:
    """Produce a census of ichnotaxa across a log corpus."""
    census: Counter = Counter()
    if not log_path.exists():
        return IchnotaxonCensus()
    paths = [log_path] if log_path.is_file() else list(log_path.rglob("*.log"))
    for p in paths:
        for line in p.read_text().splitlines():
            taxon = classify_morphotype(line)
            census[taxon] += 1
    return IchnotaxonCensus(counts=dict(census))
