"""
Unit tests for src/analytics.py

Expected values below were verified by actually running these functions
against this exact dataset before writing the assertions (see build
notes) - not guessed by hand.
"""

import unittest
from src.analytics import (
    build_earliest_status_dates, calculate_conversion_rate,
    calculate_average_transition_days, get_stage_counts,
)

# Shared sample dataset used across multiple tests below:
#   App 1: Applied (6/1) -> Interview (6/10) -> Offer (6/20)
#   App 2: Applied (6/5) -> Rejected (6/8)
#   App 3: Applied (6/1) only, still in progress
SAMPLE_EVENTS = [
    (1, "Applied", "2026-06-01"),
    (1, "Interview", "2026-06-10"),
    (1, "Offer", "2026-06-20"),
    (2, "Applied", "2026-06-05"),
    (2, "Rejected", "2026-06-08"),
    (3, "Applied", "2026-06-01"),
]


class TestBuildEarliestStatusDates(unittest.TestCase):

    def test_groups_by_application_correctly(self):
        result = build_earliest_status_dates(SAMPLE_EVENTS)
        self.assertEqual(set(result.keys()), {1, 2, 3})
        self.assertEqual(result[1]["Applied"], "2026-06-01")
        self.assertEqual(result[1]["Offer"], "2026-06-20")
        self.assertEqual(result[3], {"Applied": "2026-06-01"})

    def test_keeps_earliest_when_status_repeated(self):
        events = [
            (1, "Applied", "2026-06-05"),
            (1, "Applied", "2026-06-01"),  # earlier - should win
        ]
        result = build_earliest_status_dates(events)
        self.assertEqual(result[1]["Applied"], "2026-06-01")


class TestConversionRate(unittest.TestCase):

    def setUp(self):
        self.earliest = build_earliest_status_dates(SAMPLE_EVENTS)

    def test_applied_to_interview_rate(self):
        # 3 apps reached Applied, only 1 reached Interview -> 33.33%
        rate = calculate_conversion_rate(self.earliest, "Applied", "Interview")
        self.assertAlmostEqual(rate, 33.333333, places=4)

    def test_applied_to_rejected_rate(self):
        rate = calculate_conversion_rate(self.earliest, "Applied", "Rejected")
        self.assertAlmostEqual(rate, 33.333333, places=4)

    def test_no_data_returns_none_not_zero(self):
        # Nobody ever reached "Withdrawn" as a starting point
        rate = calculate_conversion_rate(self.earliest, "Withdrawn", "Offer")
        self.assertIsNone(rate)

    def test_full_conversion_when_all_reach_target(self):
        events = [(1, "Applied", "2026-06-01"), (1, "OA", "2026-06-03"),
                   (2, "Applied", "2026-06-01"), (2, "OA", "2026-06-04")]
        earliest = build_earliest_status_dates(events)
        rate = calculate_conversion_rate(earliest, "Applied", "OA")
        self.assertEqual(rate, 100.0)


class TestAverageTransitionDays(unittest.TestCase):

    def setUp(self):
        self.earliest = build_earliest_status_dates(SAMPLE_EVENTS)

    def test_applied_to_interview_average(self):
        # Only app 1 has both - 6/1 to 6/10 = 9 days
        avg = calculate_average_transition_days(self.earliest, "Applied", "Interview")
        self.assertEqual(avg, 9)

    def test_interview_to_offer_average(self):
        # Only app 1 has both - 6/10 to 6/20 = 10 days
        avg = calculate_average_transition_days(self.earliest, "Interview", "Offer")
        self.assertEqual(avg, 10)

    def test_no_qualifying_applications_returns_none(self):
        avg = calculate_average_transition_days(self.earliest, "OA", "Offer")
        self.assertIsNone(avg)

    def test_averages_across_multiple_applications(self):
        events = [
            (1, "Applied", "2026-06-01"), (1, "Interview", "2026-06-06"),   # 5 days
            (2, "Applied", "2026-06-01"), (2, "Interview", "2026-06-11"),  # 10 days
        ]
        earliest = build_earliest_status_dates(events)
        avg = calculate_average_transition_days(earliest, "Applied", "Interview")
        self.assertEqual(avg, 7.5)  # (5 + 10) / 2


class TestStageCounts(unittest.TestCase):

    def test_counts_correctly(self):
        counts = get_stage_counts(
            ["Applied", "Applied", "Interview"],
            ["Applied", "Interview", "Offer"]
        )
        self.assertEqual(counts, {"Applied": 2, "Interview": 1, "Offer": 0})

    def test_empty_list_gives_zero_counts(self):
        counts = get_stage_counts([], ["Applied", "Offer"])
        self.assertEqual(counts, {"Applied": 0, "Offer": 0})


if __name__ == "__main__":
    unittest.main()
