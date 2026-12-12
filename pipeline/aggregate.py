"""Step 7: the numbers behind the two dashboards.

Everything is counted per person. "All sports" counts a two-sport athlete once;
each sport counts everyone who played it, so a two-sport athlete appears in both.
"""
import re
from collections import Counter

from .careers import GROUPS, roles
from .config import ALL, SPORTS
from .contact import LINKEDIN_ONLY, NOTHING, PHONE_OR_EMAIL, SCHOOL_EMAIL_ONLY

ERAS = ["Before 2010", "2010 to 2019", "2020 or later"]
AREAS = ["Southwest Florida", "Elsewhere in Florida", "Other U.S. states", "Outside the U.S."]


def era(last_season):
    if last_season is None:
        return None
    return ERAS[0] if last_season < 2010 else (ERAS[1] if last_season < 2020 else ERAS[2])


def scopes(people):
    yield ALL, people
    for sport in SPORTS.values():
        yield sport, [p for p in people if sport in p["sports"]]


def reach_rows(people):
    rows, era_rows = [], []
    for sport, ps in scopes(people):
        cat = Counter(p["reach_category"] for p in ps)
        rows.append({
            "sport": sport, "athletes": len(ps),
            "with_contact": cat[PHONE_OR_EMAIL] + cat[LINKEDIN_ONLY],
            "no_contact": cat[SCHOOL_EMAIL_ONLY] + cat[NOTHING],
            "phone_or_email": cat[PHONE_OR_EMAIL], "linkedin_only": cat[LINKEDIN_ONLY],
            "linkedin_only_inactive": sum(1 for p in ps if p["linkedin_inactive"]),
            "fgcu_email_only": cat[SCHOOL_EMAIL_ONLY], "nothing_on_file": cat[NOTHING],
            "linkedin": sum(p["has_linkedin"] for p in ps), "phone": sum(p["has_phone"] for p in ps),
            "personal_email": sum(p["has_personal_email"] for p in ps),
        })
        for e in ERAS:
            group = [p for p in ps if p["era"] == e]
            era_rows.append({"sport": sport, "era": e, "athletes": len(group), "with_contact": sum(p["reachable"] for p in group)})
    return rows, era_rows


def employer(job):
    """'Account Executive at Northwind Logistics' -> 'Northwind Logistics'. Commas are skipped on
    purpose: in 'RN, BSN' the part after the comma is a degree, not an employer."""
    first = roles(job)[0]
    m = re.search(r"\s(?:at|@)\s+(.+)$", first) or re.search(r"\s-\s+(.+)$", first)
    return m.group(1).strip() if m else None


def career_rows(people, min_employer=3):
    summary, groups, areas, places = [], [], [], []
    for sport, ps in scopes(people):
        counted = [p for p in ps if p["counted"]]
        located = [p for p in ps if p["area"] and p["career_group"] != "STU"]
        area = Counter(p["area"] for p in located)
        summary.append({
            "sport": sport, "athletes": len(ps), "counted": len(counted),
            "current_students": sum(p["career_group"] == "STU" for p in ps),
            "playing_pro": sum(p["career_group"] == "PRO" for p in counted),
            "owners": sum(p["owns_business"] for p in counted),
            "sports_or_fitness": sum(p["in_sports"] for p in counted),
            "located": len(located), "in_florida": area["Southwest Florida"] + area["Elsewhere in Florida"],
            "in_swfl": area["Southwest Florida"], "other_us": area["Other U.S. states"], "abroad": area["Outside the U.S."],
        })
        g = Counter(p["career_group"] for p in counted)
        groups += [{"sport": sport, "group": label, "people": g[code]} for code, label in GROUPS.items()]
        areas += [{"sport": sport, "region": a, "people": area[a]} for a in AREAS]
        for kind, key, scope in (("U.S. state", "state", "Other U.S. states"), ("Country", "country", "Outside the U.S.")):
            c = Counter(p[key] for p in located if p["area"] == scope)
            places += [{"sport": sport, "kind": kind, "place": k, "people": v}
                       for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]
    emp = Counter(e for e in (employer(p["job"]) for p in people if p["counted"]) if e)
    employers = [{"employer": k, "people": v} for k, v in sorted(emp.items(), key=lambda kv: (-kv[1], kv[0])) if v >= min_employer]
    return {"summary": summary, "groups": groups, "regions": areas, "places": places, "employers": employers}


def check_rows(issues, limit=4):
    """A few examples of the data quality checks for the reach dashboard."""
    picked, seen = [], set()
    for check, what in (("shared_phone", "Same phone number, so one is probably wrong"),
                        ("shared_student_id", "Same student ID; check which one is right"),
                        ("possible_same_person", "Spelled two ways on two sheets; merged as one person"),
                        ("same_name_different_people", "Same name, different student IDs; kept as two people")):
        rows = [i for i in issues if i["check"] == check]
        if not rows:
            continue
        sports = sorted({r["sport"] for r in rows[:2]})
        who = ", ".join(dict.fromkeys(r["name"] for r in rows[:2]))
        key = (check, who)
        if key not in seen:
            seen.add(key)
            picked.append({"sport": " and ".join(sports), "who": who, "what": what})
    return picked[:limit]
