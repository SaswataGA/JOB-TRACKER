"""
database.py
-----------
Handles all SQLite interactions: schema creation, CRUD for job
applications, and an append-only status_history audit trail that
powers the funnel analytics.
"""

import sqlite3
import logging
import os
from src.models import Application, StatusHistoryEntry, TERMINAL_STAGES

logger = logging.getLogger("job_tracker.database")


class Database:
    def __init__(self, db_path: str):
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT '',
                job_link TEXT NOT NULL DEFAULT '',
                salary_range TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                current_status TEXT NOT NULL,
                date_added TEXT NOT NULL,
                follow_up_date TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                changed_date TEXT NOT NULL,
                FOREIGN KEY (application_id) REFERENCES applications(id)
            )
        """)
        self.conn.commit()
        logger.debug("Database tables verified/created.")

    # ---------------- Applications ----------------

    def add_application(self, app: Application) -> int:
        cursor = self.conn.cursor()
        cursor.execute(
            """INSERT INTO applications
               (company, role, source, job_link, salary_range, notes,
                current_status, date_added, follow_up_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (app.company, app.role, app.source, app.job_link, app.salary_range,
             app.notes, app.current_status, app.date_added, app.follow_up_date)
        )
        new_id = cursor.lastrowid

        # Every new application gets its first status_history entry too,
        # so funnel analytics has a starting point to measure from.
        cursor.execute(
            "INSERT INTO status_history (application_id, status, changed_date) VALUES (?, ?, ?)",
            (new_id, app.current_status, app.date_added)
        )
        self.conn.commit()
        logger.info("Application added: id=%s company=%s role=%s", new_id, app.company, app.role)
        return new_id

    def get_all_applications(self) -> list[Application]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM applications ORDER BY date_added DESC, id DESC")
        return [self._row_to_application(row) for row in cursor.fetchall()]

    def get_application_by_id(self, app_id: int) -> Application | None:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM applications WHERE id = ?", (app_id,))
        row = cursor.fetchone()
        return self._row_to_application(row) if row else None

    def search_applications(self, keyword: str) -> list[Application]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM applications WHERE company LIKE ? OR role LIKE ? ORDER BY date_added DESC",
            (f"%{keyword}%", f"%{keyword}%")
        )
        return [self._row_to_application(row) for row in cursor.fetchall()]

    def get_applications_needing_follow_up(self, as_of_date: str) -> list[Application]:
        """
        Return non-terminal applications whose follow_up_date has arrived
        (i.e. is today or earlier).
        """
        cursor = self.conn.cursor()
        placeholders = ",".join("?" for _ in TERMINAL_STAGES)
        cursor.execute(
            f"""SELECT * FROM applications
                WHERE follow_up_date IS NOT NULL
                AND follow_up_date <= ?
                AND current_status NOT IN ({placeholders})
                ORDER BY follow_up_date ASC""",
            (as_of_date, *TERMINAL_STAGES)
        )
        return [self._row_to_application(row) for row in cursor.fetchall()]

    def update_status(self, application_id: int, new_status: str, changed_date: str,
                       new_follow_up_date: str | None = None) -> bool:
        """
        Update an application's current status. Only writes a new
        status_history row if the status actually changed - reapplying
        the same status (e.g. just updating the follow-up date) doesn't
        pollute the audit trail with a no-op entry.
        """
        app = self.get_application_by_id(application_id)
        if not app:
            return False

        cursor = self.conn.cursor()
        if new_status != app.current_status:
            cursor.execute(
                "UPDATE applications SET current_status = ?, follow_up_date = ? WHERE id = ?",
                (new_status, new_follow_up_date, application_id)
            )
            cursor.execute(
                "INSERT INTO status_history (application_id, status, changed_date) VALUES (?, ?, ?)",
                (application_id, new_status, changed_date)
            )
            logger.info("Status updated: application_id=%s new_status=%s",
                        application_id, new_status)
        elif new_follow_up_date is not None:
            cursor.execute(
                "UPDATE applications SET follow_up_date = ? WHERE id = ?",
                (new_follow_up_date, application_id)
            )
        self.conn.commit()
        return True

    def delete_application(self, application_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM status_history WHERE application_id = ?", (application_id,))
        cursor.execute("DELETE FROM applications WHERE id = ?", (application_id,))
        self.conn.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("Application deleted: id=%s", application_id)
        return deleted

    # ---------------- Status history / analytics support ----------------

    def get_status_history_for_application(self, application_id: int) -> list[StatusHistoryEntry]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM status_history WHERE application_id = ? ORDER BY changed_date ASC, id ASC",
            (application_id,)
        )
        return [
            StatusHistoryEntry(id=row["id"], application_id=row["application_id"],
                                status=row["status"], changed_date=row["changed_date"])
            for row in cursor.fetchall()
        ]

    def get_all_status_events(self) -> list[tuple[int, str, str]]:
        """Return every (application_id, status, changed_date) event - feeds analytics.py."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT application_id, status, changed_date FROM status_history")
        return [(row["application_id"], row["status"], row["changed_date"]) for row in cursor.fetchall()]

    def get_all_current_statuses(self) -> list[str]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT current_status FROM applications")
        return [row["current_status"] for row in cursor.fetchall()]

    # ---------------- Helpers ----------------

    @staticmethod
    def _row_to_application(row: sqlite3.Row) -> Application:
        return Application(
            id=row["id"],
            company=row["company"],
            role=row["role"],
            source=row["source"],
            job_link=row["job_link"],
            salary_range=row["salary_range"],
            notes=row["notes"],
            current_status=row["current_status"],
            date_added=row["date_added"],
            follow_up_date=row["follow_up_date"],
        )

    def close(self):
        self.conn.close()
        logger.debug("Database connection closed.")
