"""School-local duty hours and calendar date."""

from datetime import date, datetime

from flask import current_app

from staff_event_schedule import SCHOOL_TIMEZONE

DUTY_SHIFT_START = "19:00"
DUTY_SHIFT_END = "08:00"
TEST_SCHOOL_TODAY = date(2026, 9, 1)


def school_today():
    """Return the current school date, with a stable clock during tests."""
    # Most fixtures use September 1-4, 2026. Without a frozen test clock those
    # fixtures become "past" as wall-clock time advances and unrelated tests
    # start failing in the past-duty guard. Date-specific tests patch this
    # function explicitly, so they can still exercise other dates.
    if current_app.config.get("TESTING"):
        return TEST_SCHOOL_TODAY
    return datetime.now(SCHOOL_TIMEZONE).date()
