"""
main.py
-------
Command-line entry point for the Job Application Tracker.

Run with:
    python -m src.main
"""

import sys
import os
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import load_config
from src.logger_setup import setup_logging
from src.database import Database
from src.models import Application, STAGES, TERMINAL_STAGES
from src.validators import is_valid_date, is_non_empty, is_valid_stage_number, stage_from_number
from src.analytics import (
    build_earliest_status_dates, calculate_conversion_rate,
    calculate_average_transition_days, get_stage_counts,
)
from src.csv_export import export_to_csv

MENU = """
==================================
   Job Application Tracker
==================================
1. Add New Application
2. View All Applications
3. Update Application Status
4. View Application Details & History
5. Search Applications
6. Follow-Up Reminders
7. Funnel Analytics
8. Delete Application
9. Export to CSV
10. Exit
==================================
"""


def prompt(text: str) -> str:
    return input(text).strip()


def print_stage_menu():
    for i, stage in enumerate(STAGES, start=1):
        print(f"  {i}. {stage}")


def add_application_flow(db: Database, default_follow_up_days: int):
    print("\n-- Add New Application --")
    company = prompt("Company: ")
    while not is_non_empty(company):
        print("Company cannot be empty.")
        company = prompt("Company: ")

    role = prompt("Role/Position: ")
    while not is_non_empty(role):
        print("Role cannot be empty.")
        role = prompt("Role/Position: ")

    source = prompt("Source (LinkedIn/Referral/Company site/...): ")
    job_link = prompt("Job posting link (optional): ")
    salary_range = prompt("Salary range (optional): ")
    notes = prompt("Notes (optional): ")

    print("\nInitial status:")
    print_stage_menu()
    stage_str = prompt(f"Choose status [2 = Applied]: ") or "2"
    while not is_valid_stage_number(stage_str):
        print("Invalid choice.")
        stage_str = prompt("Choose status: ")
    current_status = stage_from_number(stage_str)

    follow_up_date = None
    if current_status not in TERMINAL_STAGES:
        set_reminder = prompt(f"Set follow-up reminder in {default_follow_up_days} days? (y/n) [y]: ").lower() or "y"
        if set_reminder == "y":
            follow_up_date = (date.today() + timedelta(days=default_follow_up_days)).isoformat()

    app = Application(
        id=None,
        company=company,
        role=role,
        source=source,
        job_link=job_link,
        salary_range=salary_range,
        notes=notes,
        current_status=current_status,
        date_added=date.today().isoformat(),
        follow_up_date=follow_up_date,
    )
    new_id = db.add_application(app)
    print(f"✅ Application saved with ID {new_id}.")


def view_all_applications_flow(db: Database):
    applications = db.get_all_applications()
    if not applications:
        print("\nNo applications yet.")
        return

    print(f"\n{'ID':<5}{'Company':<20}{'Role':<20}{'Status':<14}{'Follow-up'}")
    print("-" * 80)
    for a in applications:
        follow_up_display = a.follow_up_date or "-"
        print(f"{a.id:<5}{a.company:<20}{a.role:<20}{a.current_status:<14}{follow_up_display}")


def update_status_flow(db: Database, default_follow_up_days: int):
    app_id_str = prompt("\nEnter application ID to update: ")
    if not app_id_str.isdigit():
        print("❌ Invalid ID.")
        return
    app = db.get_application_by_id(int(app_id_str))
    if not app:
        print("❌ No application found with that ID.")
        return

    print(f"\nCurrent status: {app.current_status}")
    print_stage_menu()
    stage_str = prompt("New status: ")
    while not is_valid_stage_number(stage_str):
        print("Invalid choice.")
        stage_str = prompt("New status: ")
    new_status = stage_from_number(stage_str)

    new_follow_up_date = app.follow_up_date
    if new_status not in TERMINAL_STAGES:
        set_reminder = prompt(f"Set new follow-up reminder in {default_follow_up_days} days? (y/n) [n]: ").lower() or "n"
        if set_reminder == "y":
            new_follow_up_date = (date.today() + timedelta(days=default_follow_up_days)).isoformat()
    else:
        new_follow_up_date = None  # no follow-up needed once terminal

    db.update_status(app.id, new_status, date.today().isoformat(), new_follow_up_date)
    print(f"✅ Status updated to '{new_status}'.")


def view_details_flow(db: Database):
    app_id_str = prompt("\nEnter application ID: ")
    if not app_id_str.isdigit():
        print("❌ Invalid ID.")
        return
    app = db.get_application_by_id(int(app_id_str))
    if not app:
        print("❌ No application found with that ID.")
        return

    print(f"\nCompany:      {app.company}")
    print(f"Role:         {app.role}")
    print(f"Source:       {app.source or '-'}")
    print(f"Job link:     {app.job_link or '-'}")
    print(f"Salary range: {app.salary_range or '-'}")
    print(f"Notes:        {app.notes or '-'}")
    print(f"Status:       {app.current_status}")
    print(f"Follow-up:    {app.follow_up_date or '-'}")

    print("\n-- Status History --")
    history = db.get_status_history_for_application(app.id)
    for h in history:
        print(f"  {h.changed_date}: {h.status}")


def search_flow(db: Database):
    keyword = prompt("\nSearch company or role: ")
    results = db.search_applications(keyword)
    if not results:
        print("No matching applications.")
        return
    for a in results:
        print(f"  {a.id}. {a.company} — {a.role} ({a.current_status})")


def follow_up_reminders_flow(db: Database):
    pending = db.get_applications_needing_follow_up(date.today().isoformat())
    if not pending:
        print("\n🎉 No follow-ups due today.")
        return

    print("\n-- Follow-Up Reminders --")
    for a in pending:
        print(f"  ⏰ {a.company} — {a.role} (status: {a.current_status}, due: {a.follow_up_date})")


def funnel_analytics_flow(db: Database):
    events = db.get_all_status_events()
    if not events:
        print("\nNo data yet - add some applications first.")
        return

    earliest_dates = build_earliest_status_dates(events)
    current_statuses = db.get_all_current_statuses()
    stage_counts = get_stage_counts(current_statuses, STAGES)

    print("\n-- Current Pipeline (by current status) --")
    for stage, count in stage_counts.items():
        print(f"  {stage:<14} {count}")

    print("\n-- Key Conversion Rates --")
    pairs = [("Applied", "Interview"), ("Interview", "Offer"), ("Applied", "Offer")]
    for from_stage, to_stage in pairs:
        rate = calculate_conversion_rate(earliest_dates, from_stage, to_stage)
        rate_display = f"{rate:.1f}%" if rate is not None else "N/A (no data yet)"
        print(f"  {from_stage} → {to_stage}: {rate_display}")

    print("\n-- Average Time Between Stages --")
    for from_stage, to_stage in pairs[:2]:
        avg = calculate_average_transition_days(earliest_dates, from_stage, to_stage)
        avg_display = f"{avg:.1f} days" if avg is not None else "N/A (no data yet)"
        print(f"  {from_stage} → {to_stage}: {avg_display}")


def delete_application_flow(db: Database):
    app_id_str = prompt("\nEnter application ID to delete: ")
    if not app_id_str.isdigit():
        print("❌ Invalid ID.")
        return
    if db.delete_application(int(app_id_str)):
        print("✅ Application deleted.")
    else:
        print("❌ No application found with that ID.")


def export_flow(db: Database):
    file_path = prompt("\nExport file path [applications_export.csv]: ") or "applications_export.csv"
    count = export_to_csv(db, file_path)
    print(f"✅ Exported {count} applications to {file_path}.")


def main():
    config = load_config()
    logger = setup_logging(config["log_file"])
    logger.info("Application started.")

    db = Database(config["database_path"])
    default_follow_up_days = config["default_follow_up_days"]

    try:
        pending = db.get_applications_needing_follow_up(date.today().isoformat())
        if pending:
            print(f"\n👋 You have {len(pending)} application(s) due for follow-up today.")

        while True:
            print(MENU)
            choice = prompt("Choose an option: ")

            if choice == "1":
                add_application_flow(db, default_follow_up_days)
            elif choice == "2":
                view_all_applications_flow(db)
            elif choice == "3":
                update_status_flow(db, default_follow_up_days)
            elif choice == "4":
                view_details_flow(db)
            elif choice == "5":
                search_flow(db)
            elif choice == "6":
                follow_up_reminders_flow(db)
            elif choice == "7":
                funnel_analytics_flow(db)
            elif choice == "8":
                delete_application_flow(db)
            elif choice == "9":
                export_flow(db)
            elif choice == "10":
                print("Goodbye! 👋 Good luck with the search.")
                logger.info("Application exited normally.")
                break
            else:
                print("❌ Invalid option, try again.")

    except KeyboardInterrupt:
        print("\nInterrupted. Exiting safely.")
        logger.warning("Application interrupted by user.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
