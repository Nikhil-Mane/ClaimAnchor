"""Sentence splitting and text normalisation."""

import re
from functools import lru_cache
from typing import FrozenSet, List, Tuple

from .vocabulary import (
    ABBREVIATIONS,
    CACHE_SIZE,
    NEGATORS,
    NUMBER_WORDS,
    REQUIRED_MARKER,
    STOPWORDS,
    SYNONYMS,
    TENS,
)

COMPOUND_NUMBER = re.compile(
    r"\b(%s)[- ](one|two|three|four|five|six|seven|eight|nine)\b" % "|".join(TENS)
)


def split_sentences(text: str) -> List[str]:
    """Split text into sentences. Blank lines and list items also end a sentence."""
    blocks, current = [], []
    for line in text.splitlines():
        line = line.strip()
        bullet = re.match(r"(?:[-*•]|\d+[.)])\s+", line)
        starts_block = bool(bullet) or line.startswith(REQUIRED_MARKER)
        if not line or line.startswith("#") or starts_block:
            if current:
                blocks.append(" ".join(current))
                current = []
        if line and not line.startswith("#"):
            current.append(line[bullet.end():] if bullet else line)
    if current:
        blocks.append(" ".join(current))

    sentences = []
    for block in blocks:
        for abbreviation in ABBREVIATIONS:
            block = block.replace(abbreviation, abbreviation.replace(".", "\0"))
        for part in re.split(r"(?<=[.!?])\s+", block):
            part = part.replace("\0", ".").strip()
            if re.search(r"\w", part):
                sentences.append(part)
    return sentences


def split_clauses(sentence: str) -> List[str]:
    """Split a sentence where it is likely to state a second, separate fact."""
    parts = re.split(r";|,?\s+\b(?:and|but|plus|while|whereas)\b\s+", sentence)
    return [part for part in parts if terms(part)]


def stem(word: str) -> str:
    """Very light suffix stripping so that 'refunded' matches 'refunds'."""
    word = SYNONYMS.get(word, word)
    if word.isdigit() or len(word) <= 3:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    for suffix in ("able", "ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            if suffix == "s" and word.endswith("ss"):
                break
            word = word[: -len(suffix)]
            if suffix in ("ing", "ed") and word[-1] == word[-2] and word[-1] not in "lsz":
                word = word[:-1]
            break
    if len(word) > 3 and word.endswith("e") and not word.endswith("ee"):
        word = word[:-1]
    return SYNONYMS.get(word, word)


def tokenize(text: str) -> List[str]:
    """Lowercase, expand negations, normalise numbers and drop punctuation."""
    return list(_tokenize(text))


@lru_cache(maxsize=CACHE_SIZE)
def _tokenize(text: str) -> Tuple[str, ...]:
    text = text.replace(REQUIRED_MARKER, " ").lower().replace("’", "'")
    text = re.sub(r"\bcan't\b|\bcannot\b", "can not", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"n't\b", " not", text)
    # "no later than 30 days" is a limit, not a negation.
    text = re.sub(r"\bno (?:later|more) than\b", "within", text)
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    # "5.0" and "5.50" are the same values as "5" and "5.5".
    text = re.sub(
        r"\d+\.\d+", lambda m: m.group().rstrip("0").rstrip("."), text
    )
    text = COMPOUND_NUMBER.sub(
        lambda m: str(TENS[m.group(1)] + int(NUMBER_WORDS[m.group(2)])), text
    )
    text = re.sub(r"\$\s*(\d+(?:\.\d+)?)", r"\1 dollar ", text)
    text = text.replace("%", " percent ")
    words = re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+(?:'[^\W\d_]+)?", text)
    return tuple(NUMBER_WORDS.get(w.split("'")[0], w.split("'")[0]) for w in words)


@lru_cache(maxsize=CACHE_SIZE)
def terms(text: str) -> FrozenSet[str]:
    """Content terms of a text, excluding negators (compared separately)."""
    return frozenset(
        stem(word)
        for word in _tokenize(text)
        if word not in STOPWORDS and word not in NEGATORS
    )
