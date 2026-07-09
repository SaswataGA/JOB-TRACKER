"""
Unit tests for src/database.py

Uses in-memory SQLite (":memory:") so tests are fast and isolated.
"""

import unittest
from src.database import Database
from src.models import Application


def make_app(company="Google", role="SWE Intern", status="Applied",
             date_added="2026-07-01", follow_up_date=None):
    return Application(
        id=None, company=company, role=role, source="LinkedIn",
        job_link="", salary_range="", notes="", current_status=status,
        date_added=date_added, follow_up_date=follow_up_date
    )


class TestApplicationsCrud(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.close()

    def test_add_and_get_application(self):
        new_id = self.db.add_application(make_app())
        result = self.db.get_application_by_id(new_id)
        self.assertEqual(result.company, "Google")

    def test_add_application_creates_initial_history_entry(self):
        new_id = self.db.add_application(make_app(status="Applied"))
        history = self.db.get_status_history_for_application(new_id)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].status, "Applied")

    def test_search_applications_by_company(self):
        self.db.add_application(make_app(company="Google"))
        self.db.add_application(make_app(company="Microsoft"))
        results = self.db.search_applications("Goo")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].company, "Google")

    def test_search_applications_by_role(self):
        self.db.add_application(make_app(role="Backend Intern"))
        self.db.add_application(make_app(role="Frontend Intern"))
        results = self.db.search_applications("Backend")
        self.assertEqual(len(results), 1)

    def test_delete_application_removes_history_too(self):
        new_id = self.db.add_application(make_app())
        self.assertTrue(self.db.delete_application(new_id))
        self.assertIsNone(self.db.get_application_by_id(new_id))
        self.assertEqual(self.db.get_status_history_for_application(new_id), [])

    def test_delete_nonexistent_application_returns_false(self):
        self.assertFalse(self.db.delete_application(9999))


class TestStatusUpdates(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")
        self.app_id = self.db.add_application(make_app(status="Applied"))

    def tearDown(self):
        self.db.close()

    def test_update_status_changes_current_status(self):
        self.db.update_status(self.app_id, "Interview", "2026-07-10")
        app = self.db.get_application_by_id(self.app_id)
        self.assertEqual(app.current_status, "Interview")

    def test_update_status_adds_history_entry(self):
        self.db.update_status(self.app_id, "Interview", "2026-07-10")
        history = self.db.get_status_history_for_application(self.app_id)
        # original "Applied" entry + new "Interview" entry
        self.assertEqual(len(history), 2)
        self.assertEqual(history[-1].status, "Interview")

    def test_reapplying_same_status_does_not_duplicate_history(self):
        self.db.update_status(self.app_id, "Applied", "2026-07-10")
        history = self.db.get_status_history_for_application(self.app_id)
        self.assertEqual(len(history), 1)  # no new entry added

    def test_update_nonexistent_application_returns_false(self):
        self.assertFalse(self.db.update_status(9999, "Interview", "2026-07-10"))

    def test_update_status_can_set_follow_up_date(self):
        self.db.update_status(self.app_id, "Interview", "2026-07-10", "2026-07-17")
        app = self.db.get_application_by_id(self.app_id)
        self.assertEqual(app.follow_up_date, "2026-07-17")


class TestFollowUpReminders(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.close()

    def test_due_follow_up_appears(self):
        self.db.add_application(make_app(follow_up_date="2026-07-01"))
        pending = self.db.get_applications_needing_follow_up("2026-07-08")
        self.assertEqual(len(pending), 1)

    def test_future_follow_up_does_not_appear(self):
        self.db.add_application(make_app(follow_up_date="2026-08-01"))
        pending = self.db.get_applications_needing_follow_up("2026-07-08")
        self.assertEqual(len(pending), 0)

    def test_terminal_status_never_appears_even_if_overdue(self):
        app_id = self.db.add_application(make_app(status="Applied", follow_up_date="2026-07-01"))
        self.db.update_status(app_id, "Rejected", "2026-07-05")
        pending = self.db.get_applications_needing_follow_up("2026-07-08")
        self.assertEqual(len(pending), 0)

    def test_no_follow_up_date_set_does_not_appear(self):
        self.db.add_application(make_app(follow_up_date=None))
        pending = self.db.get_applications_needing_follow_up("2026-07-08")
        self.assertEqual(len(pending), 0)


class TestAnalyticsSupport(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.close()

    def test_get_all_status_events_reflects_updates(self):
        app_id = self.db.add_application(make_app(status="Applied", date_added="2026-07-01"))
        self.db.update_status(app_id, "Interview", "2026-07-05")
        events = self.db.get_all_status_events()
        statuses = {e[1] for e in events}
        self.assertEqual(statuses, {"Applied", "Interview"})

    def test_get_all_current_statuses(self):
        self.db.add_application(make_app(status="Applied"))
        self.db.add_application(make_app(status="Offer"))
        statuses = self.db.get_all_current_statuses()
        self.assertEqual(sorted(statuses), ["Applied", "Offer"])


if __name__ == "__main__":
    unittest.main()
