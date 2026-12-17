"""
Regression checks for the persona rules.

    cd backend && python scripts/check_role_rules.py

Offline and deterministic — no Graph calls, no database. Run it after touching
role_service.py or the persona settings; exits non-zero on any failure so it
can gate a deploy.

The fuzzy-matching cases are the point of this file. Typo tolerance decides who
gets HR access, and the failure mode is silent: a threshold loosened by one
character hands privileged access to a whole department without erroring. The
JA/TA case below is not hypothetical — it is a real 27-person delivery
department one edit away from a real HR department.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services import role_service as rs  # noqa: E402
from services.role_service import Role, evaluate  # noqa: E402

_failures: list[str] = []


def check(label: str, actual, expected) -> None:
    if actual == expected:
        print(f"  [OK]   {label}")
    else:
        print(f"  [FAIL] {label}\n           expected {expected!r}, got {actual!r}")
        _failures.append(label)


def user(**overrides) -> dict:
    """A permanent, enabled member — override one field per case."""
    base = {
        "displayName": "Test Person",
        "mail": "test.person@sailssoftware.com",
        "employeeId": "SS999",
        "employeeType": "Full Time",
        "jobTitle": "Software Engineer",
        "department": "EFX-I9HQ",
        "accountEnabled": True,
        "userType": "Member",
    }
    base.update(overrides)
    return base


print("\nPersona rule checks\n" + "=" * 62)

# ── The false positive that must never happen ────────────────────────────────
print("\nFuzzy matching — false-positive guards")

check(
    "'JA' is NOT matched to HR department 'TA' (27 people at stake)",
    evaluate(user(department="JA")).role,
    Role.EMPLOYEE,
)
check(
    "'AI' is NOT matched to 'IT'",
    evaluate(user(department="AI")).role,
    Role.EMPLOYEE,
)
check(
    "'SI9' is NOT matched to any HR department",
    evaluate(user(department="SI9")).role,
    Role.EMPLOYEE,
)
check(
    "'ACA' is NOT matched to 'TA'",
    evaluate(user(department="ACA")).role,
    Role.EMPLOYEE,
)
check(
    "short strings never fuzzy-match at all",
    rs.matches_any("JA", ["ta", "hr", "it"]),
    None,
)

# ── Typos that should be corrected ───────────────────────────────────────────
print("\nFuzzy matching — real typos corrected")

check(
    "'Marketting' (typo) resolves to HR via 'marketing'",
    evaluate(user(department="Marketting")).role,
    Role.HR,
)
check(
    "'Marketting' is also suppressed from the monthly email",
    evaluate(user(department="Marketting")).receives_monthly_email,
    False,
)
check(
    "transposition: 'Talent Poool' still lands in the talent pool",
    rs.in_talent_pool("Talent Poool"),
    True,
)
check(
    "separator drop: 'Paper Trial' ~ 'papertrail'",
    rs.matches_any("Paper Trial", ["papertrail"]),
    "papertrail",
)
check(
    "two edits is too far: 'Marketttting' does not match",
    rs.matches_any("Marketttting", ["marketing"]),
    None,
)

# Aliases handle departments IT genuinely creates under two names. Distinct
# from typo tolerance: these are different words, not slips, so no edit
# distance could merge them safely.
print("\nDepartment aliases")

check(
    "'Biz Dev' canonicalizes to 'business development'",
    rs.canonical_department("Biz Dev"),
    "business development",
)
check(
    "'SpeechPandit' canonicalizes to 'speechpundit'",
    rs.canonical_department("SpeechPandit"),
    "speechpundit",
)
check(
    "aliasing is case-insensitive",
    rs.canonical_department("BIZ DEV"),
    "business development",
)
check(
    "'Biz Dev' is TECH now (Business Development is no longer an HR department)",
    evaluate(user(department="Biz Dev", jobTitle="Digital Marketing Executive")).role,
    Role.EMPLOYEE,
)
check(
    "'SpeechPandit' stays EMPLOYEE (aliasing must not grant access)",
    evaluate(user(department="SpeechPandit")).role,
    Role.EMPLOYEE,
)
check(
    "'SpeechPandit' is still emailed (it is a delivery department)",
    evaluate(user(department="SpeechPandit")).receives_monthly_email,
    True,
)
check(
    "an unaliased department passes through unchanged",
    rs.canonical_department("EFX-I9HQ"),
    "efx-i9hq",
)

# Two directory records carry an employeeId that disagrees with where the
# person's resume actually lives. The override must apply at *sign-in* too,
# not just during the sync — otherwise they authenticate fine and land on an
# empty profile, which is the confusing failure this guards against.
print("\nEmployee ID overrides")

check(
    "EFX-I9HQ resolves to SS471 (Ashok Thota)",
    rs.resolve_employee_id("EFX-I9HQ"),
    "SS471",
)
check(
    "SSUS11 resolves to SS044 (Phani Sai Balantrapu)",
    rs.resolve_employee_id("SSUS11"),
    "SS044",
)
check(
    "override matching ignores case",
    rs.resolve_employee_id("efx-i9hq"),
    "SS471",
)
check(
    "an ordinary id is untouched",
    rs.resolve_employee_id("SS519"),
    "SS519",
)
check(
    "a blank id stays None",
    rs.resolve_employee_id(""),
    None,
)
check(
    "evaluate() applies the override end to end",
    evaluate(user(employeeId="EFX-I9HQ")).employee_id,
    "SS471",
)

# A project/service mailbox has no employeeId because it is not a person.
# Allowlisted admin mailboxes get a synthetic id so they can sign in; every
# OTHER account without an id must still be refused — that exemption must not
# widen into "any account without an id may sign in".
print("\nAdmin service mailboxes (no employeeId)")

admin_mailbox = "syncfolio.admin@sailssoftware.invalid"
original_admins = rs.settings.admin_email_list
try:
    rs.settings.__dict__["admin_email_list"] = original_admins + [admin_mailbox]

    decision = evaluate(user(employeeId=None, mail=admin_mailbox, jobTitle=None, department=None))
    check("allowlisted mailbox with no employeeId CAN sign in", decision.can_sign_in, True)
    check("...and gets ADMIN", decision.role, Role.ADMIN)
    check("...with a synthetic id", decision.employee_id, "ADMIN-syncfolio.admin")
    check("...flagged as a service mailbox", decision.reason, "admin_allowlist_service_mailbox")
    check("...and is never emailed", decision.receives_monthly_email, False)

    check(
        "a NON-allowlisted account with no employeeId is still refused",
        evaluate(user(employeeId=None, mail="shared.inbox@sailssoftware.invalid")).reason,
        "no_employee_id",
    )
    check(
        "the synthetic id cannot collide with a real one",
        rs.synthetic_admin_id(admin_mailbox).startswith("ADMIN-"),
        True,
    )
    check(
        "a real admin WITH an employeeId keeps it",
        evaluate(user(employeeId="SS519", mail=admin_mailbox)).employee_id,
        "SS519",
    )
finally:
    rs.settings.__dict__["admin_email_list"] = original_admins

# ── Admin is exact-match only ────────────────────────────────────────────────
print("\nAdmin allowlist — exact match only")

admin_email = rs.settings.admin_email_list[0] if rs.settings.admin_email_list else ""
if admin_email:
    near_miss = admin_email.replace("@", "x@", 1)
    check(
        "a near-miss on an admin address does NOT grant ADMIN",
        rs.resolve_role(near_miss, "EFX-I9HQ", "Software Engineer"),
        Role.EMPLOYEE,
    )
    check(
        "the exact admin address does grant ADMIN",
        rs.resolve_role(admin_email, "EFX-I9HQ", "Software Engineer"),
        Role.ADMIN,
    )

# ── Intern gating ────────────────────────────────────────────────────────────
print("\nIntern gating — both signals, NBSP tolerant")

check(
    "NBSP inside 'Intern\\xa0to Hire' is still detected",
    evaluate(user(employeeType="Intern\xa0to Hire", employeeId="T0080")).can_sign_in,
    False,
)
check(
    "'Paid Internship' is detected by substring",
    evaluate(user(employeeType="Paid Internship", employeeId="T0084")).can_sign_in,
    False,
)
check(
    "T0-prefix alone blocks, even if employeeType looks permanent",
    evaluate(user(employeeType="Full Time", employeeId="T0099")).can_sign_in,
    False,
)
check(
    "employeeType alone blocks, even with an SS id",
    evaluate(user(employeeType="Intern to Hire", employeeId="SS123")).can_sign_in,
    False,
)
check(
    "'ST008' is NOT treated as an intern (starts with S, not T)",
    evaluate(user(employeeId="ST008")).can_sign_in,
    True,
)
check(
    "an id starting with T but not T0 is not an intern by id alone",
    evaluate(user(employeeType="Full Time", employeeId="TX100")).can_sign_in,
    True,
)
check(
    "T0 id goes to interns: is_intern is set",
    evaluate(user(employeeType="Full Time", employeeId="T0123")).is_intern,
    True,
)
check(
    "'Intern' in the job title alone marks an intern, even with an SS id",
    evaluate(user(employeeType="Full Time", employeeId="SS123", jobTitle="Software Intern")).is_intern,
    True,
)
check(
    "...and blocks sign-in",
    evaluate(user(employeeType="Full Time", employeeId="SS123", jobTitle="Software Intern")).reason,
    "intern_not_permanent",
)
check(
    "'Intern' title with stray spacing is still caught",
    evaluate(user(jobTitle=" Intern")).is_intern,
    True,
)
check(
    "'International Sales Manager' is NOT an intern (whole-word match)",
    evaluate(user(jobTitle="International Sales Manager")).is_intern,
    False,
)
check(
    "converted: permanent type, SS id and a real title is not an intern",
    evaluate(user(employeeType="Full Time", employeeId="SS600", jobTitle="Software Engineer")).is_intern,
    False,
)
check(
    "blank employeeType does not imply intern",
    evaluate(user(employeeType=None)).can_sign_in,
    True,
)

# ── Deny rules ───────────────────────────────────────────────────────────────
print("\nDeny rules")

check("guests denied", evaluate(user(userType="Guest")).reason, "guest_account")
check(
    "disabled accounts denied",
    evaluate(user(accountEnabled=False)).reason,
    "account_disabled",
)
check(
    "missing employeeId denied",
    evaluate(user(employeeId=None)).reason,
    "no_employee_id",
)
check(
    "denied users are never emailed",
    evaluate(user(userType="Guest")).receives_monthly_email,
    False,
)

# ── Persona assignment ───────────────────────────────────────────────────────
print("\nPersona assignment")

check(
    "Support department gets HR",
    evaluate(user(department="Support", jobTitle="Talent Acquisition Manager")).role,
    Role.HR,
)
for dept in (
    "Operations", "BPO", "Marketing", " support ",
    "Core HR", "Human Resources", "Talent Acquisition", "Talent Mobility",
):
    check(f"{dept.strip()} department gets HR", evaluate(user(department=dept)).role, Role.HR)
for dept in (
    "Cloud Delivery", "AI", "Products", "Talent Pool", "Intern", "JA", "Frontlands", "Papertrail",
    "Finance", "Information Technology", "Immigration Support",
):
    check(f"{dept} is TECH (EMPLOYEE)", evaluate(user(department=dept)).role, Role.EMPLOYEE)
check(
    "the retired HR departments no longer grant HR",
    [evaluate(user(department=d)).role for d in ("HR", "TM", "TA", "Finance", "IT", "Management")],
    [Role.EMPLOYEE] * 6,
)
check(
    "a Tech user with a blank department is TECH",
    evaluate(user(department=None, jobTitle="Technical Program Manager")).role,
    Role.EMPLOYEE,
)

print("\nLeadership titles — HR by whole-word match")
for title in (
    "CEO",
    "CBO",
    "Director of Technology",
    "Director of Technical Delivery-AI",
    "Enterprise Architect & Director of Technology",
    "Account Director",
    "Technical Delivery Manager",
    "Technology Delivery Manager",
    "Delivery Manager",
    "Principal Architect",
    "Senior Technical Architect ",
    "AVP, Healthcare Practice",
    "AVP-Engineering, Cloud Services",
    "VP of Sales (EMEA) & Head of Global Talent Operations",
    "VP-AI Solutions & Enterprise Architecture",
    "avp - sales",
):
    decision = evaluate(user(department="Cloud Delivery", jobTitle=title))
    check(f"{title!r}: HR persona", decision.role, Role.HR)
    check(f"{title!r}: NOT emailed", decision.receives_monthly_email, False)

for title in (
    "Software Architect",
    "Test Architect",
    "SDET Architect",
    "VPN Engineer",
    "Senior Software Engineer",
):
    decision = evaluate(user(department="Cloud Delivery", jobTitle=title))
    check(f"{title!r}: TECH persona", decision.role, Role.EMPLOYEE)
    check(f"{title!r}: emailed", decision.receives_monthly_email, True)

check(
    "a US-based engineer stays TECH (id prefix grants nothing)",
    evaluate(user(employeeId="SSUS09", jobTitle="Senior Software Engineer")).role,
    Role.EMPLOYEE,
)
check(
    "a US-based VP gets HR by title, not by prefix",
    evaluate(user(employeeId="SSUS03", department="AI", jobTitle="VP-AI Solutions")).role,
    Role.HR,
)
check(
    "a US-based engineer still receives the monthly email",
    evaluate(user(employeeId="SSUS09", department="EFX-I9A")).receives_monthly_email,
    True,
)
check(
    "Maternity Leave keeps the TECH persona",
    evaluate(user(department="Maternity Leave", jobTitle="Software Engineer")).role,
    Role.EMPLOYEE,
)
check(
    "Maternity Leave suppresses the monthly email",
    evaluate(user(department="Maternity Leave")).receives_monthly_email,
    False,
)
for dept in ("Support", "Operations", "BPO", "Marketing"):
    check(f"{dept}: not emailed", evaluate(user(department=dept)).receives_monthly_email, False)
check(
    "client delivery staff are emailed",
    evaluate(user(department="Cloud Delivery")).receives_monthly_email,
    True,
)

# ── Talent Pool / bench ──────────────────────────────────────────────────────
print("\nTalent Pool -> bench")

pooled = evaluate(user(department="Talent Pool"))
check("Talent Pool member is in the pool", pooled.in_talent_pool, True)
check("...and can sign in (bench, not intern)", (pooled.can_sign_in, pooled.is_intern), (True, False))
check("...as TECH", pooled.role, Role.EMPLOYEE)
check(
    "an engineer on a project is not in the pool",
    evaluate(user(department="Cloud Delivery")).in_talent_pool,
    False,
)

# ── Result ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 62)
if _failures:
    print(f"{len(_failures)} CHECK(S) FAILED:")
    for name in _failures:
        print(f"   - {name}")
    raise SystemExit(1)
print("All checks passed.\n")
