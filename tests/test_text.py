import unittest

from claimanchor.text import split_clauses, split_sentences, terms, tokenize


class SplittingTests(unittest.TestCase):
    def test_decimals_abbreviations_and_bullets(self):
        text = "Fees are $2.50. Some items, e.g. food, are final.\n- No refunds"
        self.assertEqual(len(split_sentences(text)), 3)

    def test_wrapped_lines_join_and_headings_are_skipped(self):
        text = "# Refunds\nRefunds are allowed\nwithin 30 days."
        self.assertEqual(split_sentences(text), ["Refunds are allowed within 30 days."])

    def test_clauses(self):
        self.assertEqual(len(split_clauses("Refunds are allowed and shipping is free")), 2)


class NormalisationTests(unittest.TestCase):
    def test_number_words(self):
        self.assertEqual(tokenize("seventy eighty"), ["70", "80"])
        self.assertEqual(tokenize("twenty-five days"), ["25", "days"])

    def test_trailing_decimal_zeros(self):
        self.assertEqual(tokenize("5.0 5.50 2.05"), ["5", "5.5", "2.05"])

    def test_accented_words_stay_whole(self):
        self.assertIn("café", tokenize("Café orders"))

    def test_word_forms_match(self):
        self.assertEqual(terms("refunded shipping"), terms("refunds ships"))


if __name__ == "__main__":
    unittest.main()
