"""Data types shared across the checker."""

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Dict, List, Optional, Set

from .facts import Conflict


class Verdict(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partially_supported"
    UNSUPPORTED = "unsupported"
    CONTRADICTED = "contradicted"  # extended mode only
    OFF_TOPIC = "off_topic"  # extended mode only


@dataclass(frozen=True)
class Match:
    """How well one reference sentence backs one claim or clause."""

    claim: str
    sentence: str
    coverage: float  # share of claim terms found in the evidence
    similarity: float  # Jaccard similarity, used to break ties
    shared: Set[str]
    missing: Set[str]
    numbers: List[Conflict]
    negation: bool  # True when claim and evidence disagree on negation
    conflict: bool  # same topic, but a number or negation differs
    full: bool  # every term, number and negation matches


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: Verdict
    evidence: Optional[str]
    reason: str

    def to_dict(self) -> Dict[str, Optional[str]]:
        return {**asdict(self), "verdict": self.verdict.value}
