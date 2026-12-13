# FGCU Letterwinners: Where Former Athletes Go

[![tests](https://github.com/salvamtzromo/fgcu-alumni-career-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/salvamtzromo/fgcu-alumni-career-analysis/actions/workflows/tests.yml)

Information about FGCU's former student-athletes was spread across different spreadsheets and platforms, with no single database. That made two simple questions hard to answer: **how many of them can we still reach, and what do they do after FGCU?**

I pulled the records together into one master workbook with a tab for each of the 15 sports, researched each person's job, location, LinkedIn and contact details by hand, and built two dashboards for the athletics staff. This repo turns the cleanup and analysis into a repeatable Python pipeline. It runs on synthetic data, so no real student information is public.

**Live dashboards (demo data):** [Where Eagles Go](https://salvamtzromo.github.io/fgcu-alumni-career-analysis/careers.html) · [Alumni Reach](https://salvamtzromo.github.io/fgcu-alumni-career-analysis/reach.html)

**Skills:** Python (pandas) · SQL (PostgreSQL, window functions) · data quality checks · process automation · LLM step with human review · accuracy checks against an answer key · pytest · D3.js dashboards · reporting to non-technical staff

![Where Eagles Go dashboard](images/dashboard_careers.png)

## What I found (real data)

These are the real totals from the master workbook. Counts only, no names.

| | |
|---|---|
| Former athletes in the database | **1,867** across 15 sports (47 played two) |
| Can be contacted | **1,182 (63%)** by phone, personal email or LinkedIn |
| Career path known | **654 (35%)** |
| Still in sports or fitness | **23%** of those with a known career |
| Live in Florida | **52%** of those with a known location (19% in Southwest Florida) |

- **Older alumni are the hardest to reach.** We have contact info for 46% of athletes whose last season was before 2010, compared with 70% for 2010 to 2019 and 73% for 2020 or later.
- **685 athletes (37%) still have no usable contact.** 572 have nothing on file and 113 only have an old school email, which stops working after graduation.
- **Sales, finance and business operations are the most common paths** (14%, 13% and 13% of known careers), ahead of coaching (8%) and playing pro (7%).
- **Each sport has its own pattern.** 29% of baseball alumni with a known job work in sales, 26% of women's basketball alumni coach, and 27% of men's golf alumni work in finance.
- **41 former athletes own a business**, and 15% of those with a known location live outside the U.S., most often in Canada and Germany.

## How it works

```mermaid
flowchart LR
    S[Records spread across<br/>spreadsheets and platforms] -->|gathered by hand| A[Master workbook<br/>one tab per sport]
    A --> B[One master table<br/>1,914 rows]
    B --> C[Match people<br/>across sports]
    C --> D[13 data quality<br/>checks]
    D --> E[Contact, career and<br/>location per person]
    E --> F[CSV outputs<br/>and reports]
    E --> G[Dashboards on<br/>GitHub Pages]
    F --> H[(PostgreSQL)]
```

The first step was done by hand: I gathered the records from the different sources into the workbook and researched each person. Everything after that is code, and `python -m pipeline.run` does every step:

1. **Load** (`pipeline/load.py`). Reads the workbook's 15 sport tabs, maps their different headers (`Grad Year` or `Grad Yr`, `Phone #` or `Phone`) to one set of names, and stacks them into one table with a sport column. A header it doesn't know stops the run instead of being skipped.
2. **Match people** (`pipeline/people.py`). Two-sport athletes show up on two tabs. Rows are matched by name, and two cases are flagged for a person to decide: the same athlete spelled two ways, and two different people with the same name. The decisions are saved in `data/all_sports/person_overrides.csv`, so they don't get lost the next time the data is updated.
3. **Check data quality** (`pipeline/quality.py`). 13 checks, listed below. Nothing is fixed automatically. Every flagged row goes into [a report](outputs/data_quality_report.md) for a person to look at.
4. **Contact** (`pipeline/contact.py`). Finds the best way to reach each person. A school email doesn't count, and an email counts as personal by its domain, whichever column it was typed in.
5. **Careers** (`pipeline/careers.py`). Sorts each job title into one of 14 career fields. Clear titles are sorted by rules. Unclear ones like "Analyst" or "Open to new opportunities" go to a review queue instead of being guessed.
6. **Places** (`pipeline/places.py`). Turns free text like "Cape Coral / Miami" into an area, state and country.
7. **Outputs.** Clean CSVs, the two reports, and the two dashboards in `docs/`.

### Data quality checks

| What it catches | Why it matters |
|---|---|
| The same athlete spelled two ways on two sheets | They would be counted twice |
| Two different people with the same name | They would be merged into one |
| Two people with the same phone number or student ID | One of them is wrong |
| A personal email typed in the school email column (or the other way around) | The person looks unreachable when they aren't |
| Student ID that couldn't be matched (`NO MATCH`, `CHECK MANUALLY`) | Can't connect the athlete to school records |
| LinkedIn found, but no job or location on it | The profile is probably old |
| Number of letters doesn't match the seasons listed | One of the two was typed wrong |
| The same job headline on two people, one with no LinkedIn | A job was pasted into the wrong row |
| Two phone numbers in one cell, placeholders like `?` or `n/a`, locations that can't be placed | Small fixes that keep the counts right |

### Sorting careers, and checking the sorting

In the real project, job titles were sorted one by one with AI assistance. To make that repeatable, the pipeline uses rules plus a review queue, and it measures the rules against a reviewer's answer key. On the demo data:

| | |
|---|---|
| Job titles checked | 699 |
| Sorted by the rules | 668 (96%) |
| Rules agreed with the reviewer | 663 of 668 (99.3%) |
| Sent to a person to review | 31, plus 1 flagged by a quality check |

Every miss is an abbreviation the rules don't know. "Logistics AE" was read as operations instead of sales, and in "Sr. AE | Lighthouse Realty" the company name decided the group. They are listed in the [classification report](outputs/classification_report.md). The demo data and the rules were written by the same person, so this number shows that the check works. It doesn't show how the rules would do on new data.

**Optional LLM step.** `python -m pipeline.run --llm` sends the titles in the review queue to an LLM (Anthropic's API) and writes its suggested field and confidence next to each one in `outputs/career_review_queue.csv`. A person still makes the final call. Only job titles are sent, never names or contact info, and any suggestion that isn't one of the 14 fields is thrown out. The tests use a fake client, so they run without an API key.

## Dashboards

Each dashboard is one HTML page with the numbers built in, so it opens in any browser with no server or sign-in. Pick a sport to filter every chart. The pipeline rebuilds both pages on every run.

![Alumni Reach dashboard](images/dashboard_reach.png)

## SQL

The pipeline's CSVs load into PostgreSQL (`sql/all_sports/`), and 13 queries answer the department's questions: reach by sport and era, the top career for each sport, where alumni live, which data problems are still open, and who could come to a local alumni night. Each query has its expected result written under it, and `scripts/sql_expected.py` checks that they still match.

```sql
-- Q7. What is the most common career for each sport? (ties are all shown)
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
SELECT sport, career_group AS top_career, alumni,
       ROUND(100.0 * alumni / known_in_sport, 1) AS pct_of_known
FROM ranked
WHERE place = 1
ORDER BY sport, career_group;
```

## What I recommended to the department

1. **Combine the 15 sport tabs into one master table**, with one row per athlete per sport and a Sport column. It's easier to update, filter and connect to a dashboard. The pipeline builds this table: `outputs/roster_spots.csv`.
2. **Have graduating seniors fill out a short Microsoft Forms survey** before they leave, with their personal email, phone, LinkedIn and plans after FGCU. The answers can go straight into Excel, so future classes won't have the same LinkedIn gap.
3. **Give the file one owner** who updates it every semester.

## Run it yourself

You need Python 3.10 or newer. PostgreSQL is optional.

```bash
pip install -r requirements.txt
python scripts/generate_all_sports_data.py   # optional: rebuilds the synthetic data (same result every time)
python -m pipeline.run                       # writes outputs/ and the dashboards in docs/
pytest                                       # runs the tests

# optional: the SQL part
createdb fgcu_letterwinners
psql -d fgcu_letterwinners -f sql/all_sports/10_schema.sql
psql -d fgcu_letterwinners -f sql/all_sports/11_load.sql
psql -d fgcu_letterwinners -f sql/all_sports/12_analysis.sql
PSQL_ARGS="-d fgcu_letterwinners" pytest tests/test_sql.py
```

GitHub Actions runs the pipeline and every test, including the SQL checks on PostgreSQL 16, on each push. It also fails if the saved files in `outputs/` don't match what the pipeline produces.

## About the data in this repo

**Everything in `data/` is synthetic.** The real records include personal phone numbers and emails of former students, so they stay private. `scripts/generate_all_sports_data.py` creates 1,867 made-up people across the same 15 sports, with the same kinds of problems as the real file: different headers on each tab, two-sport athletes, a name spelled two ways, emails in the wrong column, shared phone numbers, placeholders and a pasted job. Emails use `example.com`, phone numbers use the 555-01xx range set aside for fiction, and a test checks that no real-looking contact info gets in.

## Limitations

- **Career and location info comes from public profiles**, mostly LinkedIn. The results describe the people we could find, and alumni without LinkedIn, especially older ones, are under-represented.
- **Each person counts in one career field**, based on the first job listed. Someone who sells real estate and coaches counts in real estate.
- **Season years weren't verified** in the real file. Only graduation terms were checked.
- **Job info goes out of date.** A "last verified" date on each record would show what needs a fresh look.

## Next steps

- Teach the rules common abbreviations (AE, BDR, CSM), which cause every current miss and most of the review queue
- Add a "last verified" date to each person
- Build a Power BI version connected to the master table, so the department's dashboards update with the file

## The pilot: men's soccer

The project started with one team. The first version covered 176 men's soccer letterwinners (2007 to 2025) and was done in PostgreSQL. At the time, careers were confirmed for 109 of them (62%), sales was the most common field, and 30% of those with a known career stayed in soccer. The pilot files still run: `sql/00_setup.sql` to `sql/02_analysis.sql` with `data/raw_alumni_synthetic.csv` and `data/category_lookup_synthetic.csv`.

![Men's soccer pilot](images/career_breakdown.png)

## Tools

- **Excel** to collect the records and do the research
- **Python** (pandas) for the pipeline and **pytest** for the tests
- **PostgreSQL** for the analysis queries
- **D3.js** for the dashboards, hosted on **GitHub Pages**
- **AI assistance** to speed up the coding and to sort job titles, with every number checked by the tests

## Repo structure

```
pipeline/      the Python pipeline, one file per step, plus the dashboard templates
scripts/       synthetic data generators and the SQL result checker
data/          synthetic data: all_sports/ for the full project, two CSVs for the pilot
outputs/       what the pipeline writes: CSVs, the data quality report, the classification report
sql/           pilot queries (00 to 02) and all-sports queries (all_sports/)
docs/          the dashboards (served by GitHub Pages) and the data dictionary
tests/         pytest tests
images/        screenshots and pilot charts
```

*Built by Salvador Martinez, M.S. Data Analytics & AI, Florida Gulf Coast University.*
