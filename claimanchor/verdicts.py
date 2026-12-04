"""Deterministic rules that turn matches into a verdict."""

from typing import List, Tuple

from .matching import best_match
from .models import ClaimResult, Match, Verdict
from .text import split_clauses, stem, terms, tokenize
from .vocabulary import PARTIAL_THRESHOLD, STOPWORDS

# A verdict plus the reference sentences that fully support some of the claim.
Judgement = Tuple[ClaimResult, List[str]]


def explain(match: Match) -> str:
    """A short human-readable reason for a result that is not full support."""
    problems = []
    for value, unit, stated in match.numbers:
        label = f"{value} {unit}(s)" if unit else value
        other = ", ".join(
            f"{v} {unit}(s)" if unit and " " not in v else v for v in stated
        )
        problems.append(f"claim says {label}; reference says {other}")
    # Only mention negation when the sentence is actually about the claim.
    if match.negation and match.coverage > PARTIAL_THRESHOLD:
        problems.append("negation differs between claim and reference")
    # Report the claim's own words, not their internal stems.
    missing = match.missing - {value for value, _, _ in match.numbers}
    words = [
        w for w in tokenize(match.claim) if w not in STOPWORDS and stem(w) in missing
    ]
    if words:
        problems.append(f"not found in evidence: {', '.join(dict.fromkeys(words))}")
    return "; ".join(problems)


def _no_match(claim: str, sentences: List[str], extended: bool) -> Judgement:
    claim_terms = terms(claim)
    off_topic = (
        extended
        and bool(claim_terms)
        and not any(claim_terms & terms(s) for s in sentences)
    )
    result = ClaimResult(
        claim,
        Verdict.OFF_TOPIC if off_topic else Verdict.UNSUPPORTED,
        None,
        "No reference sentence shares meaningful terms with the claim.",
    )
    return result, []


def _judge_parts(
    claim: str, whole: Match, parts: List[Match], extended: bool
) -> Judgement:
    """Judge a claim that no single sentence fully supports."""
    supported_by = [p.sentence for p in parts if p.full]
    evidence = " ".join(dict.fromkeys(supported_by)) or whole.sentence
    conflicting = next((p for p in parts if p.conflict), None)

    if len(parts) > 1 and len(supported_by) == len(parts):
        verdict = Verdict.SUPPORTED
        reason = "Each part of the claim is supported by the reference."
    elif supported_by:
        verdict = Verdict.PARTIAL
        bad = next(p for p in parts if not p.full)
        reason = f"Only part of the claim is supported; {explain(bad)}."
        if bad.shared and bad.sentence not in evidence:
            evidence = f"{evidence} {bad.sentence}"
    else:
        reason = explain(whole).capitalize() + "."
        if conflicting:
            verdict = Verdict.CONTRADICTED if extended else Verdict.UNSUPPORTED
            evidence = conflicting.sentence
        elif whole.coverage >= PARTIAL_THRESHOLD and not (
            whole.numbers or whole.negation
        ):
            verdict = Verdict.PARTIAL
        else:
            verdict = Verdict.UNSUPPORTED

    return ClaimResult(claim, verdict, evidence, reason), supported_by


def judge(claim: str, sentences: List[str], extended: bool = False) -> Judgement:
    """Decide how well the reference sentences support one claim."""
    whole = best_match(claim, sentences)
    if whole is None or not whole.shared:
        return _no_match(claim, sentences, extended)
    if whole.full:
        result = ClaimResult(
            claim,
            Verdict.SUPPORTED,
            whole.sentence,
            "All key terms, numbers and negation match the evidence.",
        )
        return result, [whole.sentence]
    clauses = split_clauses(claim)
    parts = (
        [best_match(c, sentences) for c in clauses] if len(clauses) > 1 else [whole]
    )
    return _judge_parts(claim, whole, parts, extended)
