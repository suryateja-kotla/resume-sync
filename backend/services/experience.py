"""
Experience that keeps counting.

`total_exp` and `current_skill_exp` are stored as plain numbers, true on the day
they were entered. Nothing ever advanced them, so everyone's experience stayed
frozen at the July import. Rather than rewrite the rows on a timer, the stored
number is treated as "X years as of date D" and aged whenever it is read.

Pure functions: no I/O, so they are checked offline in
scripts/check_employee_updates.py.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

_DAYS_PER_YEAR = 365.25


def _aware(value: Any) -> Optional[datetime]:
    """Mongo hands back naive datetimes that are really UTC."""
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _years_since(value: Any, now: datetime) -> float:
    start = _aware(value)
    if not start:
        return 0.0
    return max(0.0, (now - start).total_seconds() / 86400 / _DAYS_PER_YEAR)


def _number(value: Any) -> float:
    return float(value) if isinstance(value, (int, float)) and value > 0 else 0.0


def aged(value: Any, as_of: Any, now: datetime) -> float:
    """`value` years as of `as_of`, brought forward to `now`. 0 stays 0: it
    means "not provided", and unknown experience does not accumulate."""
    years = _number(value)
    return years + _years_since(as_of, now) if years else 0.0


def live_experience(
    summary: dict[str, Any] | None,
    resume: dict[str, Any] | None,
    hire_date: Any,
    now: datetime | None = None,
) -> tuple[Optional[float], Optional[float]]:
    """(total, current skill) experience in years today; None when unknown.

    Total comes from the skill profile, falling back to the resume. Time served
    here is a floor, since nobody can have less experience than their tenure.
    Tenure is never used on its own: for a senior hire with no profile or resume
    yet it would claim a few months, so "unknown" is the honest answer.
    """
    now = now or datetime.now(timezone.utc)
    if not summary and not resume:
        return None, None
    summary, resume = summary or {}, resume or {}

    # Rows saved before exp_as_of existed were last confirmed at updated_at.
    as_of = summary.get("exp_as_of") or summary.get("updated_at")
    total = aged(summary.get("total_exp"), as_of, now) or aged(
        resume.get("total_experience"),
        resume.get("total_experience_as_of") or resume.get("updated_at"),
        now,
    )
    total = max(total, _years_since(hire_date, now))

    skill = min(aged(summary.get("current_skill_exp"), as_of, now), total)
    return (round(total, 1) or None, round(skill, 1) or None)
