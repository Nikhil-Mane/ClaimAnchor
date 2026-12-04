"""Word lists, markers and thresholds. Tune the checker here."""

PARTIAL_THRESHOLD = 0.5  # share of claim terms needed for partial support
CONFLICT_THRESHOLD = 0.6  # topic overlap needed before calling something a conflict

# Filler words. Negation, quantifiers ("only", "all") and conditions
# ("within", "before", "after", "must") are deliberately NOT listed.
STOPWORDS = set(
    "a an the is are was were be been being am do does did have has had "
    "will would can could may might should shall of to in on at for from by "
    "with as and or but also plus that this these those it its they them their "
    "there here you your we our i he she his her customer customers "
    "which who what when if then than so such any some please available "
    "offer offers offered".split()
)

# A deliberately small table; extend it for a particular policy domain.
SYNONYMS = {
    "purchased": "buy",
    "purchase": "buy",
    "purchases": "buy",
    "bought": "buy",
    "delivery": "deliver",
    "deliveries": "deliver",
    "cost": "fee",
    "costs": "fee",
    "charge": "fee",
    "charges": "fee",
}

NEGATORS = {"not", "no", "never", "without", "non"}

NUMBER_WORDS = {
    word: str(value)
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}
TENS = dict(
    twenty=20, thirty=30, forty=40, fifty=50,
    sixty=60, seventy=70, eighty=80, ninety=90,
)
NUMBER_WORDS.update({word: str(value) for word, value in TENS.items()})
NUMBER_WORDS["hundred"] = "100"

UNITS = {"minute", "hour", "day", "week", "month", "year", "percent", "dollar", "item"}

ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Mr.", "Mrs.", "Ms.", "Dr.", "U.S.")

REQUIRED_MARKER = "[REQUIRED]"

# Texts remembered by the normalisation caches. Each text is compared many times.
CACHE_SIZE = 20_000
