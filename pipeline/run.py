"""Run the whole pipeline on the synthetic data.

    python -m pipeline.run          # rules + review decisions from the answer key
    python -m pipeline.run --llm    # also ask an LLM to suggest groups for the review queue

Reads  data/all_sports/raw/*.csv, person_overrides.csv, answer_key_careers.csv
Writes outputs/*.csv and *.md, and the dashboards in docs/
"""
import argparse
import csv
import datetime
import os

from . import aggregate, careers, contact, dashboard, places, quality
from .config import DATA_DIR, DOCS_DIR, OUTPUT_DIR, RAW_DIR
from .load import load_sheets, season_years
from .people import assign_people, read_overrides


def read_answer_key(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["source_ref"]: {"group": r["group"], "owns_business": r["owns_business"] == "1",
                                  "in_sports": r["in_sports"] == "1", "job": r["job"]} for r in csv.DictReader(f)}


def build_people(spots, answer_key, flagged_refs):
    """One record per person, plus the career review queue."""
    people, queue = [], []
    ordered = spots.sort_values(["sport_order", "source_row"])
    for person_id, group_df in ordered.groupby("person_id", sort=True):
        rows = group_df.to_dict("records")
        seasons = [y for r in rows for y in season_years(r)]
        last_season = max(seasons) if seasons else None
        job_row = next((r for r in rows if r["job"]), None)
        code, classified_by, owner, in_sports = None, None, False, False
        if job_row:
            rule_code, rule_status, owner, in_sports = careers.classify(job_row["job"])
            flagged = job_row["source_ref"] in flagged_refs
            if rule_status == "review" or flagged:
                decision = answer_key.get(job_row["source_ref"])
                queue.append({"source_ref": job_row["source_ref"], "job": job_row["job"], "rule_result": rule_code or "",
                              "reason": "flagged by a data quality check" if flagged else "rules could not place it",
                              "reviewer_group": decision["group"] if decision else ""})
                if decision:
                    code, owner, in_sports, classified_by = decision["group"], decision["owns_business"], decision["in_sports"], "reviewed"
                else:
                    classified_by = "needs review"
            else:
                code, classified_by = rule_code, "rules"
        loc_row = next((r for r in rows if places.parse_location(r["location"])), None)
        area, state, country = places.parse_location(loc_row["location"]) if loc_row else (None, None, None)
        record = {
            "person_id": int(person_id), "full_name": rows[0]["full_name"],
            "sports": [r["sport"] for r in rows], "last_season": last_season, "era": aggregate.era(last_season),
            **contact.person_contact(rows),
            "job": job_row["job"] if job_row else None, "job_ref": job_row["source_ref"] if job_row else None,
            "career_group": code, "classified_by": classified_by,
            "counted": code in careers.GROUPS, "owns_business": bool(owner and code in careers.GROUPS),
            "in_sports": bool(in_sports and code in careers.GROUPS),
            "location": loc_row["location"] if loc_row else None, "area": area, "state": state, "country": country,
        }
        people.append(record)
    return people, queue


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def classification_report(stats, queue):
    lines = ["# Career classification report", "",
             "The rules label what they can; everything else goes to a review queue.",
             "Accuracy is measured against the reviewer's answer key (data/all_sports/answer_key_careers.csv).", "",
             "| | |", "|---|---:|",
             f"| Job titles checked | {stats['titles']} |",
             f"| Labeled by the rules | {stats['auto_labeled']} ({stats['auto_share']:.0%}) |",
             f"| Rules agreed with the reviewer | {stats['auto_correct']} of {stats['auto_labeled']} ({stats['auto_accuracy']:.1%}) |",
             f"| Sent to review | {stats['sent_to_review']} |", ""]
    if stats["misses"]:
        lines += ["## Where the rules and the reviewer disagreed", "", "| Reviewer | Rules | Titles |", "|---|---|---:|"]
        label = {**careers.GROUPS, **careers.NOT_COUNTED}
        lines += [f"| {label.get(a, a)} | {label.get(b, b)} | {n} |" for (a, b), n in stats["misses"].most_common()]
        lines.append("")
    lines += ["## Review queue", "", f"{len(queue)} titles. See `career_review_queue.csv`.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--llm", action="store_true", help="ask an LLM to suggest groups for the review queue")
    args = ap.parse_args(argv)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. one master table from the 15 sport tabs
    spots = load_sheets(RAW_DIR)
    # 2. who is who
    overrides = read_overrides(os.path.join(DATA_DIR, "person_overrides.csv"))
    name_only = assign_people(spots, [])
    spots = assign_people(spots, overrides)
    # 3. data quality
    issues = quality.run_checks(spots, name_only, overrides)
    flagged = {i["source_ref"] for i in issues if i["check"] == "pasted_job"}
    # 4-6. contact, careers, places, per person
    answer_key = read_answer_key(os.path.join(DATA_DIR, "answer_key_careers.csv"))
    people, queue = build_people(spots, answer_key, flagged)
    if args.llm and queue:
        from .llm_classify import suggest_groups
        suggestions = suggest_groups([q["job"] for q in queue])
        for q in queue:
            q["llm_suggestion"], q["llm_confidence"] = suggestions.get(q["job"], (None, None))
    evaluated = [{"job": p["job"], "group": answer_key[p["job_ref"]]["group"]} for p in people
                 if p["job_ref"] in answer_key and answer_key[p["job_ref"]]["group"] != "EXC"]
    stats = careers.evaluate(evaluated)

    # outputs for SQL and for people to read
    spot_rows = []
    for r in spots.to_dict("records"):
        years = season_years(r)
        spot_rows.append({**r, "first_season": min(years) if years else None, "last_season": max(years) if years else None,
                          "seasons_listed": len(years)})
    write_csv(os.path.join(OUTPUT_DIR, "roster_spots.csv"), spot_rows,
              ["person_id", "sport", "source_ref", "full_name", "first_season", "last_season", "seasons_listed", "letters",
               "grad_term", "major", "uin"])
    label = {**careers.GROUPS, **careers.NOT_COUNTED}
    people_rows = [{**p, "sports": "; ".join(p["sports"]), "career_group": label.get(p["career_group"], "") if p["career_group"] else ""}
                   for p in people]
    write_csv(os.path.join(OUTPUT_DIR, "people.csv"), people_rows,
              ["person_id", "full_name", "sports", "last_season", "era", "reach_category", "reachable", "has_linkedin",
               "has_phone", "has_personal_email", "linkedin_inactive", "job", "career_group", "counted", "classified_by",
               "owns_business", "in_sports", "location", "area", "state", "country"])
    write_csv(os.path.join(OUTPUT_DIR, "quality_issues.csv"), issues, ["check", "sport", "source_ref", "name", "detail", "status"])
    write_csv(os.path.join(OUTPUT_DIR, "career_review_queue.csv"), queue,
              ["source_ref", "job", "rule_result", "reason", "llm_suggestion", "llm_confidence", "reviewer_group"])
    with open(os.path.join(OUTPUT_DIR, "data_quality_report.md"), "w", encoding="utf-8") as f:
        f.write(quality.report_markdown(issues, len(spots)))
    with open(os.path.join(OUTPUT_DIR, "classification_report.md"), "w", encoding="utf-8") as f:
        f.write(classification_report(stats, queue))

    # dashboards
    sports_rows, era_rows = aggregate.reach_rows(people)
    reach = {"sports": sports_rows, "eras": era_rows, "checks": aggregate.check_rows(issues)}
    career = aggregate.career_rows(people)
    generated = datetime.date.today().strftime("%B %d, %Y").replace(" 0", " ")
    dashboard.write_dashboards(DOCS_DIR, reach, career, generated)

    total = sports_rows[0]
    print(f"{len(spots):,} roster rows -> {len(people):,} people "
          f"({sum(len(p['sports']) > 1 for p in people)} played two sports)")
    print(f"contact info: {total['with_contact']:,} of {total['athletes']:,} ({total['with_contact'] / total['athletes']:.0%})")
    print(f"careers known: {career['summary'][0]['counted']:,}; rules labeled {stats['auto_share']:.0%} "
          f"with {stats['auto_accuracy']:.1%} agreement; {len(queue)} sent to review")
    print(f"data quality issues: {len(issues)}")
    return people, issues, reach, career, stats


if __name__ == "__main__":
    main()
