import unittest

from claimanchor.facts import is_negated, number_conflicts, quantities


class FactTests(unittest.TestCase):
    def test_negation(self):
        self.assertTrue(is_negated("Gift cards can't be refunded"))
        self.assertFalse(is_negated("Return it no later than 30 days"))

    def test_quantities(self):
        self.assertEqual(quantities("$1,000 within 5 business days"),
                         {("1000", "dollar"), ("5", "day")})

    def test_conflicts(self):
        self.assertTrue(number_conflicts("within 60 days", "within 30 days"))
        self.assertFalse(number_conflicts("within thirty days", "within 30 days"))


if __name__ == "__main__":
    unittest.main()
