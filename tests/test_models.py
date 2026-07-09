"""Unit tests for src/models.py"""

import unittest
from src.models import Application, StatusHistoryEntry, STAGES


class TestApplication(unittest.TestCase):

    def test_valid_application(self):
        app = Application(id=None, company="Google", role="SWE Intern",
                           source="LinkedIn", job_link="", salary_range="",
                           notes="", current_status="Applied", date_added="2026-07-08")
        self.assertEqual(app.company, "Google")

    def test_empty_company_raises(self):
        with self.assertRaises(ValueError):
            Application(id=None, company="  ", role="SWE Intern",
                        source="", job_link="", salary_range="", notes="",
                        current_status="Applied", date_added="2026-07-08")

    def test_empty_role_raises(self):
        with self.assertRaises(ValueError):
            Application(id=None, company="Google", role="",
                        source="", job_link="", salary_range="", notes="",
                        current_status="Applied", date_added="2026-07-08")

    def test_invalid_status_raises(self):
        with self.assertRaises(ValueError):
            Application(id=None, company="Google", role="SWE Intern",
                        source="", job_link="", salary_range="", notes="",
                        current_status="NotARealStage", date_added="2026-07-08")

    def test_invalid_date_added_raises(self):
        with self.assertRaises(ValueError):
            Application(id=None, company="Google", role="SWE Intern",
                        source="", job_link="", salary_range="", notes="",
                        current_status="Applied", date_added="08-07-2026")

    def test_invalid_follow_up_date_raises(self):
        with self.assertRaises(ValueError):
            Application(id=None, company="Google", role="SWE Intern",
                        source="", job_link="", salary_range="", notes="",
                        current_status="Applied", date_added="2026-07-08",
                        follow_up_date="not-a-date")

    def test_is_terminal_true_for_offer(self):
        app = Application(id=None, company="Google", role="SWE Intern",
                           source="", job_link="", salary_range="", notes="",
                           current_status="Offer", date_added="2026-07-08")
        self.assertTrue(app.is_terminal())

    def test_is_terminal_false_for_applied(self):
        app = Application(id=None, company="Google", role="SWE Intern",
                           source="", job_link="", salary_range="", notes="",
                           current_status="Applied", date_added="2026-07-08")
        self.assertFalse(app.is_terminal())


class TestStatusHistoryEntry(unittest.TestCase):

    def test_valid_entry(self):
        entry = StatusHistoryEntry(id=None, application_id=1, status="Interview",
                                    changed_date="2026-07-08")
        self.assertEqual(entry.status, "Interview")

    def test_invalid_status_raises(self):
        with self.assertRaises(ValueError):
            StatusHistoryEntry(id=None, application_id=1, status="FakeStage",
                               changed_date="2026-07-08")


if __name__ == "__main__":
    unittest.main()
