-- =====================================================================
-- ALL SPORTS, STEP 1: CREATE THE TABLES
-- The Python pipeline (python -m pipeline.run) does the cleaning and
-- writes three CSV files to outputs/. These tables hold them so the
-- results can be queried, joined, or connected to Power BI.
--
--   roster_spots   one row per athlete per sport (the "master table":
--                  all 15 sport tabs stacked, with a sport column)
--   people         one row per person, with contact, career and location
--   quality_issues every row a data quality check flagged
-- =====================================================================

DROP TABLE IF EXISTS quality_issues;
DROP TABLE IF EXISTS roster_spots;
DROP TABLE IF EXISTS people;

CREATE TABLE people (
    person_id          INTEGER PRIMARY KEY,
    full_name          TEXT    NOT NULL,
    sports             TEXT    NOT NULL,   -- "Volleyball; Beach volleyball" for two-sport athletes
    last_season        INTEGER,            -- year the person's last season ended
    era                TEXT,               -- Before 2010 / 2010 to 2019 / 2020 or later
    reach_category     TEXT    NOT NULL,   -- best contact we have (see docs/data_dictionary.md)
    reachable          BOOLEAN NOT NULL,   -- has a phone, a personal email or a LinkedIn
    has_linkedin       BOOLEAN NOT NULL,
    has_phone          BOOLEAN NOT NULL,
    has_personal_email BOOLEAN NOT NULL,
    linkedin_inactive  BOOLEAN NOT NULL,   -- LinkedIn only, and it shows no job or location
    job                TEXT,
    career_group       TEXT,               -- one of 14 career fields
    counted            BOOLEAN NOT NULL,   -- FALSE for students, grad school and unclear titles
    classified_by      TEXT,               -- rules / reviewed
    owns_business      BOOLEAN NOT NULL,
    in_sports          BOOLEAN NOT NULL,   -- plays, coaches or works in sports or fitness
    location           TEXT,
    area               TEXT,               -- Southwest Florida / Elsewhere in Florida / Other U.S. states / Outside the U.S.
    state              TEXT,
    country            TEXT
);

CREATE TABLE roster_spots (
    person_id      INTEGER NOT NULL REFERENCES people (person_id),
    sport          TEXT    NOT NULL,
    source_ref     TEXT    PRIMARY KEY,    -- sheet and row in the original workbook, e.g. BASE:27
    full_name      TEXT    NOT NULL,
    first_season   INTEGER,
    last_season    INTEGER,
    seasons_listed INTEGER,
    letters        INTEGER,
    grad_term      TEXT,
    major          TEXT,
    uin            TEXT                    -- student ID, or NO MATCH / CHECK MANUALLY
);

CREATE INDEX ON roster_spots (person_id);

CREATE TABLE quality_issues (
    issue_id   SERIAL PRIMARY KEY,
    check_name TEXT NOT NULL,
    sport      TEXT,
    source_ref TEXT,
    full_name  TEXT,
    detail     TEXT,
    status     TEXT NOT NULL                -- open / resolved in person_overrides.csv
);
