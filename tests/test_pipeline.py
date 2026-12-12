"""Tests for the letterwinners pipeline. Run from the repo root with: pytest"""
import glob
import json
import os
import re
import types

import pytest

from pipeline import aggregate, careers, contact, dashboard, quality
from pipeline.config import DATA_DIR, RAW_DIR, SPORTS
from pipeline.llm_classify import suggest_groups
from pipeline.load import load_sheets, season_years, standard_name
from pipeline.people import assign_people, name_key, read_overrides
from pipeline.places import parse_location
from pipeline.run import build_people, read_answer_key


@pytest.fixture(scope="module")
def built():
    """Run every step in memory (nothing is written to disk)."""
    spots = load_sheets(RAW_DIR)
    overrides = read_overrides(os.path.join(DATA_DIR, "person_overrides.csv"))
    name_only = assign_people(spots, [])
    spots = assign_people(spots, overrides)
    issues = quality.run_checks(spots, name_only, overrides)
    flagged = {i["source_ref"] for i in issues if i["check"] == "pasted_job"}
    answer_key = read_answer_key(os.path.join(DATA_DIR, "answer_key_careers.csv"))
    people, queue = build_people(spots, answer_key, flagged)
    return types.SimpleNamespace(spots=spots, name_only=name_only, overrides=overrides, issues=issues,
                                 answer_key=answer_key, people=people, queue=queue)


# ---------------------------------------------------------------- loading

def test_fifteen_sheets_become_one_table(built):
    assert len(built.spots) == 1914
    assert set(built.spots["sport"]) == set(SPORTS.values())
    assert built.spots["source_ref"].is_unique


def test_different_headers_map_to_the_same_column():
    assert standard_name("Phone #") == standard_name("phone") == "phone"
    assert standard_name("Job ") == "job"
    with pytest.raises(KeyError):
        standard_name("Favorite Color")


def test_season_labels_become_the_year_the_season_ended():
    row = {"season_1": "2015-16", "season_2": "2017", "season_3": None, "season_4": ""}
    assert season_years(row) == [2016, 2017]


# ---------------------------------------------------------------- people

def test_two_sport_athletes_are_counted_once(built):
    assert len(built.people) == 1867
    assert sum(len(p["sports"]) == 2 for p in built.people) == 47


def test_name_key_ignores_accents_spacing_and_asterisks():
    assert name_key("José  Pérez*") == "jose perez"


def test_merge_and_split_decisions_are_applied(built):
    before = dict(zip(built.name_only["source_ref"], built.name_only["person_id"]))
    after = dict(zip(built.spots["source_ref"], built.spots["person_id"]))
    merge = next(o for o in built.overrides if o["action"] == "merge")
    assert before[merge["source_ref"]] != before[merge["target_ref"]]      # spelled two ways
    assert after[merge["source_ref"]] == after[merge["target_ref"]]        # now one person
    split = next(o for o in built.overrides if o["action"] == "split")
    name = built.spots.loc[built.spots["source_ref"] == split["source_ref"], "full_name"].item()
    refs = built.spots.loc[built.spots["full_name"] == name, "source_ref"].tolist()
    assert len(refs) == 2
    assert len({before[r] for r in refs}) == 1                             # same name ...
    assert len({after[r] for r in refs}) == 2                              # ... two people


# ---------------------------------------------------------------- contact

def test_contact_rules():
    def person(**cells):
        return contact.person_contact([cells])

    only_school = person(school_email="jdoe1@eagle.example.edu")
    assert only_school["reach_category"] == contact.SCHOOL_EMAIL_ONLY and not only_school["reachable"]

    swapped = person(school_email="jane.doe@example.com")                  # personal email in the wrong column
    assert swapped["has_personal_email"] and swapped["reach_category"] == contact.PHONE_OR_EMAIL

    stale = person(linkedin="https://www.linkedin.com/in/jane-doe-demo-1/")
    assert stale["reach_category"] == contact.LINKEDIN_ONLY and stale["reachable"] and stale["linkedin_inactive"]

    active = person(linkedin="https://www.linkedin.com/in/jane-doe-demo-1/", job="Teacher")
    assert not active["linkedin_inactive"]

    assert not person(phone="555-01")["has_phone"]                         # too short to be a phone number
    assert person()["reach_category"] == contact.NOTHING


def test_contact_on_either_sheet_counts_for_a_two_sport_athlete():
    rows = [{"school_email": "jdoe1@eagle.example.edu"}, {"phone": "(239) 555-0142"}]
    assert contact.person_contact(rows)["reachable"]


# ---------------------------------------------------------------- places

@pytest.mark.parametrize("text, expected", [
    ("Fort Myers, FL", ("Southwest Florida", "Florida", "United States")),
    ("Tampa, FL", ("Elsewhere in Florida", "Florida", "United States")),
    ("Charlotte, NC", ("Other U.S. states", "North Carolina", "United States")),
    ("Austin, Texas", ("Other U.S. states", "Texas", "United States")),
    ("London, England", ("Outside the U.S.", None, "United Kingdom")),
    ("Cape Coral / Miami", ("Southwest Florida", "Florida", "United States")),   # the first place counts
    ("?", None),
])
def test_parse_location(text, expected):
    assert parse_location(text) == expected


def test_every_location_in_the_data_is_understood(built):
    with_location = [p for p in built.people if p["location"]]
    assert with_location and all(p["area"] for p in with_location)
    assert not [i for i in built.issues if i["check"] == "location_not_understood"]


# ---------------------------------------------------------------- data quality

PLANTED = {  # problems the data generator puts in on purpose, and how many rows each
    "possible_same_person": 2, "same_name_different_people": 2, "shared_phone": 2, "shared_student_id": 4,
    "personal_email_in_school_column": 4, "school_email_in_personal_column": 3, "two_phone_numbers": 3,
    "letters_vs_seasons": 6, "pasted_job": 1,
}


@pytest.mark.parametrize("check, rows", PLANTED.items())
def test_planted_problems_are_found(built, check, rows):
    assert sum(i["check"] == check for i in built.issues) == rows


def test_decided_cases_are_marked_resolved(built):
    for i in built.issues:
        if i["check"] in ("possible_same_person", "same_name_different_people"):
            assert i["status"].startswith("resolved")


def test_a_pasted_job_is_not_counted_as_a_career(built):
    ref = next(i["source_ref"] for i in built.issues if i["check"] == "pasted_job")
    person = next(p for p in built.people if p["job_ref"] == ref)
    assert not person["counted"]
    assert any(q["source_ref"] == ref for q in built.queue)


# ---------------------------------------------------------------- careers

@pytest.mark.parametrize("title, group", [
    ("Account Executive at Northwind Logistics", "SAL"),
    ("Data Scientist at Palmetto Bank", "TEC"),                     # the employer's name doesn't decide
    ("Operations Manager at Gulfview Realty", "BIZ"),
    ("Hotel Operations Supervisor at Cypress Software", "HOS"),
    ("Account Executive at Bay City Sharks", "SPB"),                # working for a team is sports business
    ("Professional Soccer Player at Metro United FC", "PRO"),
    ("Real Estate Agent | Assistant Coach", "RE"),                  # the first role listed decides
    ("Bluefin Holdings | Enterprise Sales Executive", "SAL"),                # an employer first, then the role
    ("Owner, Atlas Group", "BIZ"),
    ("Founder, Seabreeze Media", "MKT"),
    ("Co-founder at Summit Ventures / Sales Consultant", "BIZ"),
    ("Athletic Trainer at Brightline Health", "HLT"),
    ("Retail Sales Associate", "HOS"),
    ("Firefighter/EMT", "LAW"),
    ("FGCU Student", "STU"),
])
def test_classify_examples(title, group):
    assert careers.classify(title)[0] == group


@pytest.mark.parametrize("title", ["Analyst", "Coordinator", "Open to new opportunities", "Leadership | Teamwork | Growth"])
def test_vague_titles_go_to_review(title):
    assert careers.classify(title)[:2] == (None, "review")


def test_owner_and_sports_flags():
    assert careers.classify("Owner, Coastal Fitness Studio")[2:] == (True, True)
    assert careers.classify("Real Estate Agent | Assistant Coach")[3]
    assert not careers.classify("Insurance Agent")[3]


def test_rules_match_the_reviewer(built):
    rows = [{"job": p["job"], "group": built.answer_key[p["job_ref"]]["group"]} for p in built.people
            if p["job_ref"] in built.answer_key and built.answer_key[p["job_ref"]]["group"] != "EXC"]
    stats = careers.evaluate(rows)
    assert stats["auto_share"] >= 0.90      # the rules label at least 9 in 10 titles
    assert stats["auto_accuracy"] >= 0.98   # and agree with the reviewer at least 98% of the time


def test_everyone_with_a_job_gets_a_decision(built):
    assert all(p["classified_by"] in ("rules", "reviewed") for p in built.people if p["job"])


# ---------------------------------------------------------------- dashboards

def test_reach_numbers_add_up(built):
    sports, eras = aggregate.reach_rows(built.people)
    for row in sports:
        assert row["with_contact"] + row["no_contact"] == row["athletes"]
        assert row["phone_or_email"] + row["linkedin_only"] == row["with_contact"]
        assert row["fgcu_email_only"] + row["nothing_on_file"] == row["no_contact"]
        assert sum(e["athletes"] for e in eras if e["sport"] == row["sport"]) == row["athletes"]
    assert sports[0]["athletes"] == 1867


def test_career_numbers_add_up(built):
    data = aggregate.career_rows(built.people)
    for s in data["summary"]:
        groups = sum(g["people"] for g in data["groups"] if g["sport"] == s["sport"])
        regions = sum(r["people"] for r in data["regions"] if r["sport"] == s["sport"])
        assert groups == s["counted"]
        assert regions == s["located"]
        assert s["in_florida"] + s["other_us"] + s["abroad"] == s["located"]
    assert all(e["people"] >= 3 for e in data["employers"])


def test_employer_is_read_from_the_title():
    assert aggregate.employer("Account Executive at Northwind Logistics") == "Northwind Logistics"
    assert aggregate.employer("RN, BSN") is None                     # a degree, not an employer


def test_dashboard_page_has_no_leftover_placeholders():
    page = dashboard.render("reach.html", "Test", {"note": "</script> stays inside the data"}, "January 1, 2027")
    assert "{{" not in page
    assert "</script> stays" not in page                             # can't close the script tag early
    raw = re.search(r'<script type="application/json" id="app-data">(.*?)</script>', page, re.S).group(1)
    assert json.loads(raw.replace("<\\/", "</"))["note"].startswith("</script>")


# ---------------------------------------------------------------- privacy

def test_demo_data_has_no_real_contact_details(built):
    for path in glob.glob(os.path.join(RAW_DIR, "*.csv")):
        text = open(path, encoding="utf-8").read()
        for email in re.findall(r"[\w.+-]+@[\w.-]+", text):
            assert re.search(r"@(example\.(com|org|net)|eagle\.example\.edu)$", email), email
        for url in re.findall(r"linkedin\.com/in/[\w-]+", text):
            assert "-demo-" in url, url
    phones = [p for p in built.spots["phone"] if p]
    assert phones
    for cell in phones:
        for phone in cell.split(" / "):
            assert re.sub(r"\D", "", phone)[-7:-3] == "5550", phone   # 555-01xx numbers are reserved for fiction


# ---------------------------------------------------------------- optional LLM step

class FakeClient:
    """Stands in for the Anthropic client so the test needs no key and no network."""

    def __init__(self, reply):
        self.reply, self.calls = reply, 0
        self.messages = self

    def create(self, **kwargs):
        self.calls += 1
        return types.SimpleNamespace(content=[types.SimpleNamespace(text=self.reply)])


def test_llm_suggestions_are_checked():
    reply = 'Here you go: [{"title": "Sr. AE", "group": "SAL", "confidence": 0.9},' \
            ' {"title": "Ninja", "group": "XYZ", "confidence": 0.4}]'
    client = FakeClient(reply)
    out = suggest_groups(["Sr. AE", "Ninja"], client=client)
    assert out["Sr. AE"] == ("SAL", 0.9)
    assert out["Ninja"] == (None, 0.4)                               # a made-up group is thrown out
    assert client.calls == 1


def test_llm_is_not_called_with_nothing_to_review():
    client = FakeClient("[]")
    assert suggest_groups([], client=client) == {}
    assert client.calls == 0
