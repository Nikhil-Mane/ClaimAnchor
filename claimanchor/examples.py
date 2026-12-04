"""Self-written example policy and answers, used by --demo and the tests."""

POLICY = """\
[REQUIRED] Customers may request a refund within 30 days of purchase.
A receipt is required for every refund.
Gift cards cannot be refunded.
Standard shipping takes 5 business days.
"""

EXAMPLES = [
    {
        "name": "supported",
        "answer": "You can request a refund within 30 days of purchase.",
        "expected": ["supported"],
    },
    {
        "name": "unsupported",
        "answer": "Every refund includes a free bonus voucher.",
        "expected": ["unsupported"],
    },
    {
        "name": "partially_supported",
        "answer": "You can request a refund within 30 days and receive a free voucher.",
        "expected": ["partially_supported"],
    },
    {
        "name": "multiple_claims",
        "answer": (
            "A receipt is required for every refund. "
            "Standard shipping takes 2 business days. "
            "Gift cards cannot be refunded."
        ),
        "expected": ["supported", "unsupported", "supported"],
    },
]
