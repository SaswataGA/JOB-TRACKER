"""Unit tests for src/validators.py"""

import unittest
from src.validators import is_valid_date, is_non_empty, is_valid_stage_number, stage_from_number
from src.models import STAGES


class TestValidators(unittest.TestCase):

    def test_valid_date(self):
        self.assertTrue(is_valid_date("2026-07-08"))

    def test_invalid_date_format(self):
        self.assertFalse(is_valid_date("08/07/2026"))

    def test_non_empty_string(self):
        self.assertTrue(is_non_empty("Google"))

    def test_whitespace_only_is_empty(self):
        self.assertFalse(is_non_empty("   "))

    def test_valid_stage_number_in_range(self):
        self.assertTrue(is_valid_stage_number("1"))
        self.assertTrue(is_valid_stage_number(str(len(STAGES))))

    def test_invalid_stage_number_zero(self):
        self.assertFalse(is_valid_stage_number("0"))

    def test_invalid_stage_number_too_high(self):
        self.assertFalse(is_valid_stage_number(str(len(STAGES) + 1)))

    def test_invalid_stage_number_non_numeric(self):
        self.assertFalse(is_valid_stage_number("abc"))

    def test_stage_from_number_first(self):
        self.assertEqual(stage_from_number("1"), STAGES[0])

    def test_stage_from_number_last(self):
        self.assertEqual(stage_from_number(str(len(STAGES))), STAGES[-1])


if __name__ == "__main__":
    unittest.main()
