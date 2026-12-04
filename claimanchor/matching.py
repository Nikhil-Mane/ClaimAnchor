"""Finding the reference sentence that best matches a claim."""

import re
from functools import lru_cache
from typing import AbstractSet, List, Optional, Tuple

from .facts import is_negated, number_conflicts
from .models import Match
from .text import terms
from .vocabulary import CACHE_SIZE, CONFLICT_THRESHOLD

SEGMENT_BOUNDARY = r";|,?\s+\b(?:but|whereas)\b\s+"


@lru_cache(maxsize=CACHE_SIZE)
def segments_of(sentence: str) -> Tuple[str, ...]:
    return tuple(s for s in re.split(SEGMENT_BOUNDARY, sentence) if terms(s))


def relevant_segment(claim_terms: AbstractSet[str], sentence: str) -> str:
    """Narrow a sentence to the segment that holds everything the claim shares.

    This stops a negation elsewhere in a long sentence ("..., but sale items
    cannot") from leaking into the comparison.
    """
    segments = segments_of(sentence)
    if len(segments) < 2:
        return sentence
    best = max(segments, key=lambda s: len(claim_terms & terms(s)))
    if claim_terms & terms(best) != claim_terms & terms(sentence):
        return sentence
    return best


def compare(claim: str, sentence: str) -> Match:
    """Compare one claim (or clause) with one reference sentence."""
    claim_terms = terms(claim)
    segment = relevant_segment(claim_terms, sentence)
    evidence_terms = terms(segment)
    shared = claim_terms & evidence_terms
    missing = claim_terms - evidence_terms
    union = claim_terms | evidence_terms

    words = {t for t in claim_terms if not t[0].isdigit()}
    topic = len(words & evidence_terms) / len(words) if words else 0.0

    numbers = number_conflicts(claim, segment)
    negation = is_negated(claim) != is_negated(segment)
    return Match(
        claim=claim,
        sentence=sentence,
        coverage=len(shared) / len(claim_terms) if claim_terms else 0.0,
        similarity=len(shared) / len(union) if union else 0.0,
        shared=shared,
        missing=missing,
        numbers=numbers,
        negation=negation,
        conflict=topic >= CONFLICT_THRESHOLD
        and len(shared) >= 2
        and bool(numbers or negation),
        full=bool(claim_terms) and not missing and not numbers and not negation,
    )


def best_match(claim: str, sentences: List[str]) -> Optional[Match]:
    """Pick full support first, then highest coverage. Ties keep document order."""
    return max(
        (compare(claim, sentence) for sentence in sentences),
        key=lambda m: (m.full, m.coverage, not m.numbers, m.similarity),
        default=None,
    )
