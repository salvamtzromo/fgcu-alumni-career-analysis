"""Step 2: decide which roster rows belong to the same person.

Two-sport athletes appear on two sheets. Most of the time the name matches
exactly, so rows are grouped by a normalized name. Two cases need a person to
decide, and those decisions live in data/all_sports/person_overrides.csv:

  merge  the same athlete spelled two ways (found by find_possible_duplicates)
  split  two different people who share a name (found by find_same_name_conflicts)
"""
import csv
import difflib
import os
import re
import unicodedata

from .config import MENS_SHEETS, UIN_NOT_FOUND


def name_key(name):
    """Lowercase, no accents, single spaces: 'José  Pérez*' -> 'jose perez'."""
    text = unicodedata.normalize("NFKD", name.replace("*", "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().lower()


def read_overrides(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def assign_people(spots, overrides):
    """Add person_key and person_id columns to the roster spots."""
    keys = {ref: name_key(name) for ref, name in zip(spots["source_ref"], spots["full_name"])}
    for o in overrides:
        if o["action"] == "merge":
            keys[o["source_ref"]] = keys[o["target_ref"]]
        elif o["action"] == "split":
            keys[o["source_ref"]] = keys[o["source_ref"]] + "|" + o["source_ref"]
        else:
            raise ValueError(f"Unknown override action: {o['action']}")
    spots = spots.copy()
    spots["person_key"] = spots["source_ref"].map(keys)
    order = {}
    for key in spots.sort_values(["sport_order", "source_row"])["person_key"]:
        order.setdefault(key, len(order) + 1)
    spots["person_id"] = spots["person_key"].map(order)
    return spots


def _uin(value):
    return value if value and value not in UIN_NOT_FOUND and value.isdigit() else None


def find_same_name_conflicts(spots):
    """Rows grouped as one person whose student IDs disagree: maybe two different people."""
    issues = []
    for key, group in spots.groupby("person_key"):
        uins = {u for u in map(_uin, group["uin"]) if u}
        if group["sport_code"].nunique() > 1 and len(uins) > 1:
            issues.append({"person_key": key, "rows": list(group["source_ref"]), "names": list(group["full_name"]),
                           "detail": "Same name on two sheets, but different student IDs"})
    return issues


def find_possible_duplicates(spots, cutoff=0.8):
    """Different names on different sheets that look like one person spelled two ways."""
    people = spots.drop_duplicates("person_key")[["person_key", "full_name", "last_name", "sport_code", "uin", "grad_term", "source_ref"]]
    issues = []
    for _, same_last in people.groupby(people["last_name"].fillna("").str.lower()):
        rows = same_last.to_dict("records")
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if a["sport_code"] == b["sport_code"] or (a["sport_code"] in MENS_SHEETS) != (b["sport_code"] in MENS_SHEETS):
                    continue
                first_a, first_b = a["full_name"].split()[0].lower(), b["full_name"].split()[0].lower()
                same_id = bool(_uin(a["uin"])) and _uin(a["uin"]) == _uin(b["uin"])
                similar = difflib.SequenceMatcher(None, first_a, first_b).ratio() >= cutoff
                same_grad = bool(a["grad_term"]) and a["grad_term"] == b["grad_term"] and a["grad_term"] != "n/a"
                if first_a != first_b and similar and (same_id or same_grad):
                    issues.append({"rows": [a["source_ref"], b["source_ref"]], "names": [a["full_name"], b["full_name"]],
                                   "detail": "Similar names on two sheets" + (" with the same student ID" if same_id else "")})
    return issues
