"""
Regression checks for live experience and reissued employee ids.

    cd backend && python scripts/check_employee_updates.py

Offline and deterministic — no Graph calls, no database. Exits non-zero on any
failure. The re-key cases matter most: a wrong match hands one person's resume
and history to somebody else.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.directory_sync import _find_reissued_record  # noqa: E402
from services.experience import live_experience  # noqa: E402
from services.role_service import has_staff_id  # noqa: E402

_failures: list[str] = []


def check(label: str, actual, expected) -> None:
    if actual == expected:
        print(f"  [OK]   {label}")
    else:
        print(f"  [FAIL] {label}\n           expected {expected!r}, got {actual!r}")
        _failures.append(label)


NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)
YEAR_AGO = datetime(2026, 1, 1)  # naive, as Mongo returns it


def exp(summary=None, resume=None, hired=None):
    return live_experience(summary, resume, hired, NOW)


print("\nExperience")
check(
    "both figures advance with time",
    exp({"total_exp": 4.0, "current_skill_exp": 2.0, "updated_at": YEAR_AGO}),
    (5.0, 3.0),
)
check(
    "exp_as_of wins over updated_at",
    exp({"total_exp": 4.0, "exp_as_of": NOW, "updated_at": YEAR_AGO}),
    (4.0, None),
)
check(
    "falls back to the resume when the profile has none",
    exp({"total_exp": 0, "updated_at": YEAR_AGO},
        {"total_experience": 6.0, "updated_at": YEAR_AGO}),
    (7.0, None),
)
check(
    "resume figure keeps its own date when other sections are edited",
    exp(None, {"total_experience": 6.0, "total_experience_as_of": YEAR_AGO, "updated_at": NOW}),
    (7.0, None),
)
check(
    "never less than time served",
    exp({"total_exp": 1.0, "updated_at": NOW}, None, datetime(2024, 1, 1)),
    (3.0, None),
)
check("unknown stays unknown for a new hire", exp(None, None, YEAR_AGO), (None, None))
check(
    "skill experience is capped at the total",
    exp({"total_exp": 2.0, "current_skill_exp": 9.0, "updated_at": NOW}),
    (2.0, 2.0),
)
check(
    "a joining date in the future adds nothing",
    exp({"total_exp": 2.0, "updated_at": NOW}, None, datetime(2028, 1, 1)),
    (2.0, None),
)

print("\nReissued ids")


def old(**overrides) -> dict:
    return {
        "employeeId": "T0085", "entraObjectId": "obj-1", "email": "a.b@x.com",
        "fullName": "A B", "isIntern": False, "roleReason": "default_employee",
        **overrides,
    }


def find(record, in_use=(), **user):
    person = {"id": "obj-1", "mail": "A.B@x.com", "displayName": "A  B", **user}
    found = _find_reissued_record(
        person, {record["entraObjectId"]: record}, {record["email"]: record}, set(in_use)
    )
    return found and found["employeeId"]


check("same Entra account: matched", find(old()), "T0085")
check("same account, but the old id is still in use: not matched", find(old(), ["T0085"]), None)
check("recreated account, former intern: matched by email", find(old(isIntern=True), id="obj-2"), "T0085")
check(
    "recreated account, departed, same name: matched",
    find(old(roleReason="absent_from_directory"), id="obj-2"),
    "T0085",
)
check(
    "reused mailbox, different person: NOT matched",
    find(old(roleReason="absent_from_directory"), id="obj-2", displayName="Someone Else"),
    None,
)
check("same email on a current employee: NOT matched", find(old(), id="obj-2"), None)

print("\nStaff ids")
for value, expected in (
    ("SS604", True), ("SSUS18", True), ("SSIC010", True),
    ("T0085", False), ("IN09", False), ("SST16", False), (None, False),
):
    check(f"{value!r}", has_staff_id(value), expected)

print("\n" + "=" * 62)
if _failures:
    print(f"{len(_failures)} CHECK(S) FAILED")
    raise SystemExit(1)
print("All checks passed.\n")
