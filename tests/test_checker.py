import unittest

from claimanchor import check
from claimanchor.examples import EXAMPLES, POLICY


def verdicts(answer, reference=POLICY, extended=False):
    return [c["verdict"] for c in check(reference, answer, extended)["claims"]]


class ExampleTests(unittest.TestCase):
    def test_examples_get_expected_verdicts(self):
        for example in EXAMPLES:
            with self.subTest(example["name"]):
                self.assertEqual(verdicts(example["answer"]), example["expected"])

    def test_supported_claim_returns_matching_evidence(self):
        claim = check(POLICY, EXAMPLES[0]["answer"])["claims"][0]
        self.assertIn("within 30 days", claim["evidence"])
        self.assertNotIn("[REQUIRED]", claim["evidence"])


class SafetyCheckTests(unittest.TestCase):
    def test_number_mismatch_is_not_supported(self):
        report = check(POLICY, "You can request a refund within 60 days of purchase.")
        self.assertEqual(report["claims"][0]["verdict"], "unsupported")
        self.assertIn("60 day", report["claims"][0]["reason"])

    def test_unit_mismatch_is_not_supported(self):
        answer = "You can request a refund within 30 months of purchase."
        self.assertEqual(verdicts(answer), ["unsupported"])

    def test_reversed_negation_is_not_supported(self):
        self.assertEqual(verdicts("Gift cards can be refunded."), ["unsupported"])

    def test_contraction_counts_as_negation(self):
        self.assertEqual(verdicts("Gift cards can't be refunded."), ["supported"])

    def test_one_wrong_part_of_two_is_partial(self):
        answer = ("A receipt is required for every refund "
                  "and standard shipping takes 2 business days.")
        self.assertEqual(verdicts(answer), ["partially_supported"])

    def test_two_true_facts_in_one_sentence_are_supported(self):
        answer = "A receipt is required for every refund and gift cards cannot be refunded."
        self.assertEqual(verdicts(answer), ["supported"])

    def test_added_detail_is_not_fully_supported(self):
        answer = "You can request a refund within 30 days of purchase by phone."
        self.assertEqual(verdicts(answer), ["partially_supported"])

    def test_negation_in_another_segment_does_not_leak(self):
        reference = "Shoes can be returned, but swimwear cannot be returned."
        self.assertEqual(verdicts("Shoes can be returned.", reference), ["supported"])
        self.assertEqual(verdicts("Swimwear can be returned.", reference), ["unsupported"])

    def test_every_claim_gets_a_verdict(self):
        for extended in (False, True):
            self.assertEqual(verdicts("No. It is.", extended=extended),
                             ["unsupported", "unsupported"])

    def test_empty_reference_supports_nothing(self):
        self.assertEqual(verdicts("Refunds are allowed.", reference=""), ["unsupported"])


class ScenarioTests(unittest.TestCase):
    REFERENCE = ("Express shipping costs $15. Members get a 10% discount. "
                 "Gift cards cannot be refunded. Standard shipping takes 5 business days.")

    def test_scenarios(self):
        cases = {
            "EXPRESS SHIPPING COSTS $15!": "supported",
            "Express shipping fee is 15 dollars.": "supported",
            "Express shipping costs $25.": "contradicted",
            "Members get a 10 percent discount.": "supported",
            "Members get a 50% discount.": "contradicted",
            "Gift cards are non-refundable.": "supported",
            "Gift cards are refundable.": "contradicted",
            "Standard shipping takes 5.0 business days.": "supported",
            "Express shipping takes 5 business days.": "partially_supported",
            "We love penguins.": "off_topic",
        }
        for answer, expected in cases.items():
            with self.subTest(answer):
                self.assertEqual(verdicts(answer, self.REFERENCE, True), [expected])


class ExtendedTests(unittest.TestCase):
    def test_contradicted(self):
        for answer in ("Gift cards can be refunded.",
                       "Standard shipping takes 2 business days."):
            with self.subTest(answer):
                self.assertEqual(verdicts(answer, extended=True), ["contradicted"])

    def test_off_topic(self):
        answer = "Penguins live in Antarctica."
        self.assertEqual(verdicts(answer, extended=True), ["off_topic"])
        self.assertEqual(verdicts(answer), ["unsupported"])

    def test_missing_required_facts(self):
        report = check(POLICY, "Gift cards cannot be refunded.")
        self.assertEqual(len(report["missing_required_facts"]), 1)
        report = check(POLICY, EXAMPLES[0]["answer"])
        self.assertEqual(report["missing_required_facts"], [])


if __name__ == "__main__":
    unittest.main()
