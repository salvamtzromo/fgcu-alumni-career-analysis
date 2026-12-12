"""Step 4: can we reach each person?

Reachable means at least one of: a LinkedIn profile, a phone number, or a
personal email. A school email doesn't count, because graduates lose access to
it. An email counts as personal by its domain, whichever column it was typed in.
"""
import re

from .config import SCHOOL_EMAIL_DOMAIN

PHONE_OR_EMAIL = "Phone or personal email"
LINKEDIN_ONLY = "LinkedIn only"
SCHOOL_EMAIL_ONLY = "School email only"
NOTHING = "Nothing on file"


def has_phone(value):
    return bool(value) and len(re.sub(r"\D", "", value)) >= 7


def emails_in(*cells):
    found = []
    for cell in cells:
        found += re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", cell or "")
    return [e.lower() for e in found]


def is_school_email(email):
    return email.endswith("@" + SCHOOL_EMAIL_DOMAIN)


def person_contact(rows):
    """rows: the roster spots of one person (dicts). Returns the contact flags for that person."""
    emails = [e for r in rows for e in emails_in(r.get("personal_email"), r.get("school_email"))]
    linkedin = any(r.get("linkedin") for r in rows)
    phone = any(has_phone(r.get("phone")) for r in rows)
    personal = any(not is_school_email(e) for e in emails)
    school = any(is_school_email(e) for e in emails)
    found_job_or_place = any(r.get("job") or r.get("location") for r in rows)
    if phone or personal:
        category = PHONE_OR_EMAIL
    elif linkedin:
        category = LINKEDIN_ONLY
    elif school:
        category = SCHOOL_EMAIL_ONLY
    else:
        category = NOTHING
    return {
        "has_linkedin": linkedin,
        "has_phone": phone,
        "has_personal_email": personal,
        "reach_category": category,
        "reachable": category in (PHONE_OR_EMAIL, LINKEDIN_ONLY),
        # a LinkedIn profile with no job or location on it looked old or inactive
        "linkedin_inactive": category == LINKEDIN_ONLY and not found_job_or_place,
    }
