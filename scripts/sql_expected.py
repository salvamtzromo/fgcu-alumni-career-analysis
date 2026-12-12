"""Store or check the expected result written under each query in a SQL file.

Each query in the file is written like this:

    -- Q1. The question in plain words
    SELECT ...;
    -- Expected:
    -- col_a | col_b
    -- 1     | 2

Usage (from the repo root, after loading the tables):

    python scripts/sql_expected.py sql/all_sports/12_analysis.sql           # check every query
    python scripts/sql_expected.py sql/all_sports/12_analysis.sql --write   # store fresh results

Connection settings for psql come from PSQL_ARGS (default: -d fgcu_letterwinners).
"""
import csv
import io
import os
import re
import shlex
import subprocess
import sys

QUERY_START = re.compile(r"^-- Q\d+\.")


def parse(text):
    """Return the file's lines and one dict per query: name, sql, and where its expected lines are."""
    lines = text.splitlines()
    queries, i = [], 0
    while i < len(lines):
        if not QUERY_START.match(lines[i]):
            i += 1
            continue
        name, sql, j = lines[i], [], i + 1
        while j < len(lines) and lines[j].strip() != "-- Expected:":
            if not lines[j].startswith("--"):
                sql.append(lines[j])
            j += 1
        if j == len(lines):
            raise ValueError(f"{name}: no '-- Expected:' line")
        k = j + 1
        while k < len(lines) and lines[k].startswith("-- ") and not QUERY_START.match(lines[k]):
            k += 1
        queries.append({"name": name, "sql": "\n".join(sql).strip(), "expected": (j + 1, k)})
        i = k
    return lines, queries


def run(sql):
    args = shlex.split(os.environ.get("PSQL_ARGS", "-d fgcu_letterwinners"))
    result = subprocess.run(["psql", *args, "-X", "-v", "ON_ERROR_STOP=1", "--csv", "-c", sql],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return list(csv.reader(io.StringIO(result.stdout)))


def as_comment(rows):
    widths = [max(len(row[c]) for row in rows) for c in range(len(rows[0]))]
    return ["-- " + " | ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip() for row in rows]


def cells(comment_lines):
    return [[c.strip() for c in line[3:].split(" | ")] for line in comment_lines]


def check(path):
    """Run every query and return a list of (query name, expected rows, actual rows) that differ."""
    lines, queries = parse(open(path, encoding="utf-8").read())
    problems = []
    for q in queries:
        start, end = q["expected"]
        expected, actual = cells(lines[start:end]), [[c.strip() for c in row] for row in run(q["sql"])]
        if expected != actual:
            problems.append((q["name"], expected, actual))
    return problems


def write(path):
    lines, queries = parse(open(path, encoding="utf-8").read())
    for q in reversed(queries):                      # from the bottom up, so line numbers stay valid
        start, end = q["expected"]
        lines[start:end] = as_comment(run(q["sql"]))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(queries)


if __name__ == "__main__":
    target = sys.argv[1]
    if "--write" in sys.argv:
        print(f"stored results for {write(target)} queries")
    else:
        bad = check(target)
        for name, expected, actual in bad:
            print(f"{name}\n  expected: {expected}\n  actual:   {actual}")
        print("all queries match" if not bad else f"{len(bad)} queries differ")
        sys.exit(1 if bad else 0)
