-- =====================================================================
-- ALL SPORTS, STEP 3: ANSWER THE QUESTIONS
-- Each query answers one question from the athletics department.
-- The expected result (on the synthetic data in this repo) is written
-- under each query. scripts/sql_expected.py checks they still match.
-- =====================================================================


-- Q1. How many athletes are in the database, and how many played two sports?
WITH per_person AS (
    SELECT person_id, COUNT(*) AS sports_played
    FROM roster_spots
    GROUP BY person_id
)
SELECT SUM(sports_played)                        AS roster_spots,
       COUNT(*)                                  AS athletes,
       COUNT(*) FILTER (WHERE sports_played > 1) AS two_sport_athletes
FROM per_person;
-- Expected:
-- roster_spots | athletes | two_sport_athletes
-- 1914         | 1867     | 47


-- Q2. The headline number: how many former athletes can we actually reach?
-- A school email doesn't count, because it stops working after graduation.
SELECT COUNT(*)                              AS athletes,
       COUNT(*) FILTER (WHERE reachable)     AS with_contact,
       ROUND(100.0 * AVG(reachable::int), 1) AS pct_with_contact
FROM people;
-- Expected:
-- athletes | with_contact | pct_with_contact
-- 1867     | 1208         | 64.7


-- Q3. What is the best contact we have for each person?
SELECT reach_category,
       COUNT(*)                                           AS athletes,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM people
GROUP BY reach_category
ORDER BY athletes DESC;
-- Expected:
-- reach_category          | athletes | pct
-- Phone or personal email | 889      | 47.6
-- Nothing on file         | 518      | 27.7
-- LinkedIn only           | 319      | 17.1
-- School email only       | 141      | 7.6


-- Q4. Which sports are easiest and hardest to reach?
-- Someone who played two sports counts once in each.
SELECT r.sport,
       COUNT(*)                                AS athletes,
       COUNT(*) FILTER (WHERE p.reachable)     AS with_contact,
       ROUND(100.0 * AVG(p.reachable::int), 1) AS pct_with_contact
FROM roster_spots r
JOIN people p USING (person_id)
GROUP BY r.sport
ORDER BY pct_with_contact DESC, r.sport;
-- Expected:
-- sport                 | athletes | with_contact | pct_with_contact
-- Beach volleyball      | 66       | 48           | 72.7
-- Men's soccer          | 176      | 124          | 70.5
-- Swimming & diving     | 159      | 111          | 69.8
-- Men's cross country   | 86       | 59           | 68.6
-- Women's tennis        | 93       | 63           | 67.7
-- Volleyball            | 99       | 66           | 66.7
-- Women's basketball    | 134      | 88           | 65.7
-- Women's cross country | 80       | 52           | 65.0
-- Men's tennis          | 90       | 58           | 64.4
-- Men's basketball      | 144      | 91           | 63.2
-- Baseball              | 316      | 199          | 63.0
-- Softball              | 184      | 114          | 62.0
-- Men's golf            | 95       | 57           | 60.0
-- Women's soccer        | 131      | 75           | 57.3
-- Women's golf          | 61       | 33           | 54.1


-- Q5. Are older alumni harder to find?
SELECT era,
       COUNT(*)                              AS athletes,
       ROUND(100.0 * AVG(reachable::int), 1) AS pct_with_contact
FROM people
GROUP BY era
ORDER BY MIN(last_season);
-- Expected:
-- era           | athletes | pct_with_contact
-- Before 2010   | 508      | 48.2
-- 2010 to 2019  | 800      | 70.1
-- 2020 or later | 559      | 71.9


-- Q6. What do alumni do after FGCU? (people with a known career only)
SELECT career_group,
       COUNT(*)                                           AS alumni,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_known
FROM people
WHERE counted
GROUP BY career_group
ORDER BY alumni DESC, career_group;
-- Expected:
-- career_group               | alumni | pct_of_known
-- Business & operations      | 102    | 15.4
-- Sales                      | 88     | 13.3
-- Finance & insurance        | 70     | 10.6
-- Coaching & fitness         | 59     | 8.9
-- Playing pro sports         | 52     | 7.8
-- Marketing & media          | 50     | 7.5
-- Healthcare & science       | 44     | 6.6
-- Hospitality & retail       | 40     | 6.0
-- Real estate & construction | 37     | 5.6
-- Law & government           | 31     | 4.7
-- Engineering & tech         | 28     | 4.2
-- Education                  | 27     | 4.1
-- HR & recruiting            | 19     | 2.9
-- Sports business & media    | 16     | 2.4


-- Q7. What is the most common career for each sport?
-- Ties are all shown.
WITH by_sport AS (
    SELECT r.sport,
           p.career_group,
           COUNT(*)                                   AS alumni,
           SUM(COUNT(*)) OVER (PARTITION BY r.sport)  AS known_in_sport
    FROM roster_spots r
    JOIN people p USING (person_id)
    WHERE p.counted
    GROUP BY r.sport, p.career_group
),
ranked AS (
    SELECT *, RANK() OVER (PARTITION BY sport ORDER BY alumni DESC) AS place
    FROM by_sport
)
SELECT sport,
       career_group                                 AS top_career,
       alumni,
       ROUND(100.0 * alumni / known_in_sport, 1)    AS pct_of_known
FROM ranked
WHERE place = 1
ORDER BY sport, career_group;
-- Expected:
-- sport                 | top_career            | alumni | pct_of_known
-- Baseball              | Sales                 | 24     | 21.2
-- Beach volleyball      | Sales                 | 6      | 23.1
-- Men's basketball      | Business & operations | 11     | 21.6
-- Men's cross country   | Finance & insurance   | 5      | 15.2
-- Men's golf            | Coaching & fitness    | 5      | 16.7
-- Men's soccer          | Playing pro sports    | 11     | 16.4
-- Men's tennis          | Finance & insurance   | 13     | 40.6
-- Softball              | Healthcare & science  | 11     | 15.1
-- Swimming & diving     | Business & operations | 11     | 18.3
-- Volleyball            | Marketing & media     | 7      | 17.9
-- Volleyball            | Sales                 | 7      | 17.9
-- Women's basketball    | Coaching & fitness    | 11     | 21.2
-- Women's cross country | Business & operations | 4      | 19.0
-- Women's cross country | Sales                 | 4      | 19.0
-- Women's golf          | Coaching & fitness    | 4      | 25.0
-- Women's soccer        | Business & operations | 5      | 13.5
-- Women's tennis        | Business & operations | 8      | 26.7


-- Q8. How many stayed in sports, and how many run their own business?
SELECT COUNT(*)                                AS known_careers,
       COUNT(*) FILTER (WHERE in_sports)       AS in_sports_or_fitness,
       ROUND(100.0 * AVG(in_sports::int), 1)   AS pct_in_sports,
       COUNT(*) FILTER (WHERE owns_business)   AS own_a_business
FROM people
WHERE counted;
-- Expected:
-- known_careers | in_sports_or_fitness | pct_in_sports | own_a_business
-- 663           | 135                  | 20.4          | 35


-- Q9. Where do alumni live now? (people with a known location only)
-- Current students are left out, since they live here for school.
SELECT area,
       COUNT(*)                                           AS alumni,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_located
FROM people
WHERE area IS NOT NULL
  AND career_group IS DISTINCT FROM 'Current student'
GROUP BY area
ORDER BY alumni DESC;
-- Expected:
-- area                 | alumni | pct_of_located
-- Elsewhere in Florida | 223    | 34.4
-- Other U.S. states    | 206    | 31.8
-- Southwest Florida    | 121    | 18.7
-- Outside the U.S.     | 98     | 15.1


-- Q10. Outside Florida, which states and countries have the most alumni?
(SELECT 'State' AS kind, state AS place, COUNT(*) AS alumni
 FROM people
 WHERE area = 'Other U.S. states'
 GROUP BY state
 ORDER BY alumni DESC, state
 LIMIT 5)
UNION ALL
(SELECT 'Country', country, COUNT(*)
 FROM people
 WHERE area = 'Outside the U.S.'
 GROUP BY country
 ORDER BY COUNT(*) DESC, country
 LIMIT 5);
-- Expected:
-- kind    | place          | alumni
-- State   | California     | 25
-- State   | North Carolina | 23
-- State   | Illinois       | 20
-- State   | Texas          | 20
-- State   | Tennessee      | 17
-- Country | Canada         | 22
-- Country | Australia      | 15
-- Country | Denmark        | 10
-- Country | France         | 8
-- Country | Germany        | 8


-- Q11. Planning a local alumni night: who lives in Southwest Florida,
-- can be reached, and what do they do?
SELECT career_group,
       COUNT(*) AS alumni
FROM people
WHERE area = 'Southwest Florida'
  AND reachable
  AND counted
GROUP BY career_group
ORDER BY alumni DESC, career_group
LIMIT 5;
-- Expected:
-- career_group          | alumni
-- Sales                 | 18
-- Business & operations | 17
-- Finance & insurance   | 15
-- Coaching & fitness    | 10
-- Marketing & media     | 9


-- Q12. Which data problems are still open, and how many rows each?
SELECT check_name,
       COUNT(*) AS rows_flagged
FROM quality_issues
WHERE status = 'open'
GROUP BY check_name
ORDER BY rows_flagged DESC, check_name;
-- Expected:
-- check_name                      | rows_flagged
-- inactive_linkedin               | 99
-- id_not_found                    | 37
-- placeholder_value               | 21
-- letters_vs_seasons              | 6
-- personal_email_in_school_column | 4
-- shared_student_id               | 4
-- school_email_in_personal_column | 3
-- two_phone_numbers               | 3
-- shared_phone                    | 2
-- pasted_job                      | 1


-- Q13. How were job titles labeled: by the rules, or by a person?
-- "counted" leaves out students, grad school and titles that don't say what the job is.
SELECT classified_by,
       COUNT(*)                          AS job_titles,
       COUNT(*) FILTER (WHERE counted)   AS counted_as_a_career
FROM people
WHERE job IS NOT NULL
GROUP BY classified_by
ORDER BY job_titles DESC;
-- Expected:
-- classified_by | job_titles | counted_as_a_career
-- rules         | 668        | 633
-- reviewed      | 32         | 30
