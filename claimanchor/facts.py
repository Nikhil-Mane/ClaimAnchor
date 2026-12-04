"""Checks for the facts that word overlap alone gets wrong: negation and numbers."""

from functools import lru_cache
from typing import FrozenSet, List, Optional, Tuple

from .text import stem, tokenize
from .vocabulary import CACHE_SIZE, NEGATORS, UNITS

Quantity = Tuple[str, Optional[str]]
Conflict = Tuple[str, Optional[str], List[str]]


@lru_cache(maxsize=CACHE_SIZE)
def is_negated(text: str) -> bool:
    return sum(word in NEGATORS for word in tokenize(text)) % 2 == 1


@lru_cache(maxsize=CACHE_SIZE)
def quantities(text: str) -> FrozenSet[Quantity]:
    """Return (value, unit) pairs, e.g. ('30', 'day'). Unit may be None."""
    words = tokenize(text)
    found = set()
    for index, word in enumerate(words):
        if not word[0].isdigit():
            continue
        unit = None
        # Look past one or two qualifiers, as in "5 business days".
        for following in words[index + 1 : index + 3]:
            if following[0].isdigit():
                break
            if stem(following) in UNITS:
                unit = stem(following)
                break
        found.add((word, unit))
    return frozenset(found)


def number_conflicts(claim: str, evidence: str) -> List[Conflict]:
    """Claim quantities for which the evidence states a different value."""
    stated = quantities(evidence)
    values = {value for value, _ in stated}
    conflicts = []
    for value, unit in sorted(quantities(claim), key=str):
        same_unit = sorted(v for v, u in stated if u == unit)
        if same_unit and value not in same_unit:
            conflicts.append((value, unit, same_unit))
        elif unit and value in values and (value, unit) not in stated:
            other = sorted(str(u) for v, u in stated if v == value)
            conflicts.append((value, unit, [f"{value} {u}" for u in other]))
    return conflicts
