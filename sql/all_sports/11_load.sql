-- =====================================================================
-- ALL SPORTS, STEP 2: LOAD THE PIPELINE OUTPUT
-- Run from the repo root, after python -m pipeline.run:
--   psql -d fgcu_letterwinners -f sql/all_sports/11_load.sql
-- =====================================================================

\copy people (person_id, full_name, sports, last_season, era, reach_category, reachable, has_linkedin, has_phone, has_personal_email, linkedin_inactive, job, career_group, counted, classified_by, owns_business, in_sports, location, area, state, country) FROM 'outputs/people.csv' WITH (FORMAT csv, HEADER true)

\copy roster_spots (person_id, sport, source_ref, full_name, first_season, last_season, seasons_listed, letters, grad_term, major, uin) FROM 'outputs/roster_spots.csv' WITH (FORMAT csv, HEADER true)

\copy quality_issues (check_name, sport, source_ref, full_name, detail, status) FROM 'outputs/quality_issues.csv' WITH (FORMAT csv, HEADER true)

-- Check: 1867 people, 1914 roster spots
SELECT (SELECT COUNT(*) FROM people)         AS people,
       (SELECT COUNT(*) FROM roster_spots)   AS roster_spots,
       (SELECT COUNT(*) FROM quality_issues) AS quality_issues;
