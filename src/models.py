"""
models.py
---------
Domain models for the job application tracker.
"""

from dataclasses import dataclass
from datetime import date

# The pipeline is intentionally flexible, not a strict state machine -
# in real job hunting, companies skip stages, revert candidates, or
# reject at any point. We track WHAT happened via status_history rather
# than enforcing a rigid set of allowed transitions.
STAGES = ["Wishlist", "Applied", "OA", "Phone Screen", "Interview", "Offer", "Rejected", "Withdrawn"]
TERMINAL_STAGES = {"Offer", "Rejected", "Withdrawn"}


@dataclass
class Application:
    """A single job application and its current state."""
    id: int | None
    company: str
    role: str
    source: str
    job_link: str
    salary_range: str
    notes: str
    current_status: str
    date_added: str
    follow_up_date: str | None = None

    def __post_init__(self):
        if not self.company.strip():
            raise ValueError("Company name cannot be empty.")
        if not self.role.strip():
            raise ValueError("Role cannot be empty.")
        if self.current_status not in STAGES:
            raise ValueError(f"current_status must be one of {STAGES}.")
        try:
            date.fromisoformat(self.date_added)
        except ValueError as exc:
            raise ValueError(f"Invalid date_added '{self.date_added}'. Use YYYY-MM-DD.") from exc
        if self.follow_up_date:
            try:
                date.fromisoformat(self.follow_up_date)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid follow_up_date '{self.follow_up_date}'. Use YYYY-MM-DD."
                ) from exc

    def is_terminal(self) -> bool:
        """True if this application has reached a final outcome."""
        return self.current_status in TERMINAL_STAGES


@dataclass
class StatusHistoryEntry:
    """A single recorded status change for an application (audit trail)."""
    id: int | None
    application_id: int
    status: str
    changed_date: str

    def __post_init__(self):
        if self.status not in STAGES:
            raise ValueError(f"status must be one of {STAGES}.")
        try:
            date.fromisoformat(self.changed_date)
        except ValueError as exc:
            raise ValueError(f"Invalid changed_date '{self.changed_date}'. Use YYYY-MM-DD.") from exc
