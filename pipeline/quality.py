"""Step 3: data quality checks.

Every check returns plain rows (check, sport, source_ref, name, detail) so the
results can go to a CSV, a Markdown report and the dashboard. Nothing is
fixed automatically: each issue is something a person should look at.
"""
import re
from collections import defaultdict

from .config import PLACEHOLDERS, SCHOOL_EMAIL_DOMAIN, UIN_NOT_FOUND
from .contact import emails_in, is_school_email
from .load import season_years
from .people import find_possible_duplicates, find_same_name_conflicts
from .places import parse_location

CHECKS = {  # check name -> what it means, in plain words
    "possible_same_person": "Similar names on two sheets; may be one athlete spelled two ways",
    "same_name_different_people": "One name on two sheets with different student IDs; may be two people",
    "shared_phone": "Two different people have the same phone number",
    "shared_student_id": "Two different people have the same student ID",
    "personal_email_in_school_column": "A personal email was typed in the School Email column",
    "school_email_in_personal_column": "A school email was typed in the Email column",
    "id_not_found": "Student ID could not be matched to school records",
    "inactive_linkedin": "LinkedIn found, but no job or location on it",
    "letters_vs_seasons": "Number of letters doesn't match the seasons listed",
    "pasted_job": "Same job headline as another person, with no LinkedIn or location; may be pasted into the wrong row",
    "two_phone_numbers": "Two phone numbers in one cell",
    "placeholder_value": "A placeholder like '?' or 'n/a' instead of a blank",
    "location_not_understood": "Location text the pipeline couldn't place",
}


def _row(check, r, detail, status="open"):
    return {"check": check, "sport": r["sport"], "source_ref": r["source_ref"], "name": r["full_name"],
            "detail": detail, "status": status}


def run_checks(spots, name_only_spots, overrides):
    """spots: person_key after person_overrides.csv. name_only_spots: person_key from names alone,
    so the duplicate checks show what was found before anyone decided."""
    issues = []
    records = spots.to_dict("records")
    by_ref = {r["source_ref"]: r for r in records}
    decided = {o["source_ref"] for o in overrides} | {o.get("target_ref") for o in overrides}

    def status(refs):
        return "resolved in person_overrides.csv" if set(refs) & decided else "open"

    for d in find_possible_duplicates(name_only_spots):
        for ref in d["rows"]:
            issues.append(_row("possible_same_person", by_ref[ref], f"{d['names'][0]} / {d['names'][1]}: {d['detail']}", status(d["rows"])))
    for d in find_same_name_conflicts(name_only_spots):
        for ref in d["rows"]:
            issues.append(_row("same_name_different_people", by_ref[ref], d["detail"], status(d["rows"])))

    by_phone, by_uin = defaultdict(set), defaultdict(set)
    for r in records:
        digits = re.sub(r"\D", "", r["phone"] or "")
        if len(digits) >= 7:
            by_phone[digits[-10:]].add(r["person_key"])
        if r["uin"] and r["uin"].isdigit():
            by_uin[r["uin"]].add(r["person_key"])
    for r in records:
        digits = re.sub(r"\D", "", r["phone"] or "")
        if len(digits) >= 7 and len(by_phone[digits[-10:]]) > 1:
            issues.append(_row("shared_phone", r, "Same phone number as another person"))
        if r["uin"] and r["uin"].isdigit() and len(by_uin[r["uin"]]) > 1:
            issues.append(_row("shared_student_id", r, "Same student ID as another person"))
        if r["uin"] in UIN_NOT_FOUND:
            issues.append(_row("id_not_found", r, r["uin"]))

        if any(not is_school_email(e) for e in emails_in(r["school_email"])):
            issues.append(_row("personal_email_in_school_column", r, "Move it to the Email column"))
        if any(is_school_email(e) for e in emails_in(r["personal_email"])):
            issues.append(_row("school_email_in_personal_column", r, f"@{SCHOOL_EMAIL_DOMAIN} address; move it to School Email"))
        if r["phone"] and len(re.sub(r"\D", "", r["phone"])) > 11:
            issues.append(_row("two_phone_numbers", r, r["phone"]))

        if r["linkedin"] and not r["job"] and not r["location"]:
            issues.append(_row("inactive_linkedin", r, "Profile found, but it looks old or inactive"))
        seasons = season_years(r)
        if r["letters"] and r["letters"].isdigit() and seasons and int(r["letters"]) != len(seasons):
            issues.append(_row("letters_vs_seasons", r, f"{r['letters']} letters, {len(seasons)} season{'' if len(seasons) == 1 else 's'} listed"))
        for col in ("location", "hometown"):
            if r[col] and r[col].strip().lower() in PLACEHOLDERS:
                issues.append(_row("placeholder_value", r, f"{col} = {r[col]!r}"))
        if r["location"] and r["location"].strip().lower() not in PLACEHOLDERS and parse_location(r["location"]) is None:
            issues.append(_row("location_not_understood", r, r["location"]))

    # a long job headline shared word for word by two people, where one has no LinkedIn or location
    by_job = defaultdict(list)
    for r in records:
        if r["job"] and len(r["job"]) >= 20:
            by_job[r["job"].lower()].append(r)
    for rows in by_job.values():
        if len({r["person_key"] for r in rows}) > 1:
            for r in rows:
                if not r["linkedin"] and not r["location"]:
                    issues.append(_row("pasted_job", r, r["job"]))
    return issues


def report_markdown(issues, total_rows):
    counts = defaultdict(int)
    for i in issues:
        counts[i["check"]] += 1
    resolved = sum(1 for i in issues if i["status"] != "open")
    lines = ["# Data quality report", "",
             f"Checked {total_rows:,} roster rows. Nothing is changed automatically; each item needs a person to look at it.",
             f"{resolved} rows were already reviewed and decided in `data/all_sports/person_overrides.csv`.", "",
             "| Check | What it means | Rows |", "|---|---|---:|"]
    for check, meaning in CHECKS.items():
        lines.append(f"| `{check}` | {meaning} | {counts.get(check, 0)} |")
    lines += ["", "## Examples", ""]
    for check in CHECKS:
        sample = [i for i in issues if i["check"] == check][:3]
        if sample:
            lines.append(f"**{check}**")
            lines += [f"- {i['sport']} row {i['source_ref'].split(':')[1]}: {i['name']} ({i['detail']})" for i in sample]
            lines.append("")
    return "\n".join(lines)
