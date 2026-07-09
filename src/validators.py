"""
validators.py
-------------
Reusable input-validation helpers for the CLI layer.
"""

from datetime import datetime
from src.models import STAGES


def is_valid_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


def is_non_empty(value: str) -> bool:
    return bool(value.strip())


def is_valid_stage(value: str) -> bool:
    return value in STAGES


def is_valid_stage_number(value: str) -> bool:
    """Check that a string is a valid 1-based index into STAGES."""
    if not value.isdigit():
        return False
    n = int(value)
    return 1 <= n <= len(STAGES)


def stage_from_number(value: str) -> str:
    """Convert a 1-based menu selection into a stage name."""
    return STAGES[int(value) - 1]
