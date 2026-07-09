"""
analytics.py
------------
Pure functions for computing funnel conversion rates and average
transition times between pipeline stages, from status-history data.
Kept free of database dependencies so it's trivial to unit test with
small hand-built datasets.
"""

from datetime import date
from statistics import mean


def build_earliest_status_dates(status_events: list[tuple[int, str, str]]) -> dict[int, dict[str, str]]:
    """
    Given a flat list of (application_id, status, changed_date) events,
    return {application_id: {status: earliest_date_iso}} - keeping only
    the EARLIEST date each status was reached per application, so a
    status re-applied later doesn't skew "time to reach" calculations.
    """
    earliest: dict[int, dict[str, str]] = {}
    for app_id, status, changed_date in status_events:
        app_dates = earliest.setdefault(app_id, {})
        if status not in app_dates or changed_date < app_dates[status]:
            app_dates[status] = changed_date
    return earliest


def calculate_conversion_rate(earliest_dates: dict[int, dict[str, str]],
                               from_status: str, to_status: str) -> float | None:
    """
    Return the percentage of applications that reached to_status among
    those that reached from_status. Returns None (not 0) if no
    application ever reached from_status - that's a "no data" case,
    not a "0% conversion" case, and callers should treat them differently.
    """
    reached_from = [app_id for app_id, dates in earliest_dates.items() if from_status in dates]
    if not reached_from:
        return None
    reached_to = [app_id for app_id in reached_from if to_status in earliest_dates[app_id]]
    return (len(reached_to) / len(reached_from)) * 100


def calculate_average_transition_days(earliest_dates: dict[int, dict[str, str]],
                                       from_status: str, to_status: str) -> float | None:
    """
    Return the average number of days between reaching from_status and
    reaching to_status, across applications that reached both - and
    only counting cases where to_status happened on or after
    from_status (guards against manually-corrected/out-of-order data).
    """
    diffs = []
    for dates in earliest_dates.values():
        if from_status in dates and to_status in dates:
            from_date = date.fromisoformat(dates[from_status])
            to_date = date.fromisoformat(dates[to_status])
            if to_date >= from_date:
                diffs.append((to_date - from_date).days)
    return mean(diffs) if diffs else None


def get_stage_counts(current_statuses: list[str], stages: list[str]) -> dict[str, int]:
    """Return {stage: count} for a list of applications' current statuses."""
    counts = {stage: 0 for stage in stages}
    for status in current_statuses:
        if status in counts:
            counts[status] += 1
    return counts
