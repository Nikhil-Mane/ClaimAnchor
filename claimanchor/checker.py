"""The public entry point: check a whole answer against a reference."""

from typing import Any, Dict

from .text import split_sentences
from .verdicts import judge
from .vocabulary import REQUIRED_MARKER


def check(reference: str, answer: str, extended: bool = False) -> Dict[str, Any]:
    """Check every claim (sentence) of the answer against the reference.

    Returns a JSON-serialisable report. ``missing_required_facts`` is present
    only when the reference marks at least one line as required.
    """
    sentences = split_sentences(reference)
    facts = [s.replace(REQUIRED_MARKER, "").strip() for s in sentences]
    required = [f for s, f in zip(sentences, facts) if s.startswith(REQUIRED_MARKER)]

    claims, covered = [], set()
    for claim in split_sentences(answer):
        result, supported_by = judge(claim, facts, extended)
        claims.append(result.to_dict())
        covered.update(supported_by)

    report: Dict[str, Any] = {"claims": claims}
    if required:
        report["missing_required_facts"] = [f for f in required if f not in covered]
    return report
