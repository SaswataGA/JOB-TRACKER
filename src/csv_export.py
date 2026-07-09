"""
csv_export.py
-------------
Exports all applications to a CSV file for backup or spreadsheet analysis.
"""

import csv
import logging
from src.database import Database

logger = logging.getLogger("job_tracker.csv_export")

CSV_HEADERS = ["id", "company", "role", "source", "job_link", "salary_range",
               "notes", "current_status", "date_added", "follow_up_date"]


def export_to_csv(db: Database, file_path: str) -> int:
    applications = db.get_all_applications()
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADERS)
        for a in applications:
            writer.writerow([a.id, a.company, a.role, a.source, a.job_link,
                              a.salary_range, a.notes, a.current_status,
                              a.date_added, a.follow_up_date or ""])

    logger.info("Exported %d applications to %s", len(applications), file_path)
    return len(applications)
