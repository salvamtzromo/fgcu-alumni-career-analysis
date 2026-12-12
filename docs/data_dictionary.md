# Data dictionary

## Full project: all 15 sports

### Raw sheets (`data/all_sports/raw/<SPORT>.csv`)
One file per sport tab, the way the department kept them. The headers are not the same on every sheet
(`Grad Year` or `Grad Yr`, `Phone #` or `Phone`, `Email` or `Personal Email`) and the contact columns are in a
different order. `pipeline/load.py` maps every header to one standard name and stops with an error if it
sees a header it doesn't know.

| Column | Meaning |
|---|---|
| First Name, Last Name, Full Name | Athlete name as typed |
| Year 1 to Year 4 | Seasons lettered, as `2016` or `2015-16` (not verified in the real file) |
| No. of Letters | Number of letters earned |
| Grad Year / Grad Yr | Graduation term, such as `Spring 2015`, or `n/a` |
| Degree/Major | Major |
| UIN | Student ID, or `NO MATCH` / `CHECK MANUALLY` when it couldn't be matched to school records |
| Hometown | From the roster |
| Email / Personal Email | Personal email (sometimes a school email was typed here) |
| School Email | School email (sometimes a personal email was typed here) |
| Phone / Phone # | Phone in any format; a few cells have two numbers |
| LinkedIn | Profile URL |
| Job | Current job headline from a public profile |
| Location | Current city, state or country as typed |

Codes: MSOC, WSOC, MXC, WXC, VB, MBB, WBB, SWIM, BASE, SOFT, BVB, MGOLF, WGOLF, MTEN, WTEN (`pipeline/config.py`).

### Decisions made by a person (`data/all_sports/`)
| File | Meaning |
|---|---|
| `person_overrides.csv` | `merge` two rows that are the same athlete spelled two ways, or `split` two different people who share a name. `source_ref` and `target_ref` point to sheet and row, like `WSOC:68`. |
| `answer_key_careers.csv` | The reviewer's career group for every job title. Used for titles the rules send to review, and to measure how often the rules agree with the reviewer. |

### roster_spots (`outputs/roster_spots.csv`)
The master table: one row per athlete per sport, all 15 sheets stacked.

| Column | Meaning |
|---|---|
| person_id | Same number on every row of the same person |
| sport | Sport name |
| source_ref | Sheet and row in the original file, like `BASE:27` |
| full_name | Name |
| first_season, last_season | Year the first and last listed seasons ended |
| seasons_listed | How many seasons are listed |
| letters | Letters earned |
| grad_term, major, uin | As typed |

### people (`outputs/people.csv`)
One row per person.

| Column | Meaning |
|---|---|
| sports | Every sport the person played, separated by `; ` |
| last_season, era | Last season, and Before 2010 / 2010 to 2019 / 2020 or later |
| reach_category | Best contact on file: `Phone or personal email`, `LinkedIn only`, `School email only`, `Nothing on file` |
| reachable | True for the first two. A school email doesn't count, because graduates lose access to it |
| has_linkedin, has_phone, has_personal_email | Each channel on its own. An email counts as personal by its domain, whichever column it was in |
| linkedin_inactive | LinkedIn only, and no job or location could be found on it |
| job | Job headline |
| career_group | One of 14 career fields, or Current student / Grad school or other study / Headline doesn't name a job |
| counted | True when career_group is one of the 14 fields |
| classified_by | `rules` or `reviewed` |
| owns_business, in_sports | Owner or founder; plays, coaches or works in sports or fitness |
| location, area, state, country | Location as typed, and where it is: Southwest Florida / Elsewhere in Florida / Other U.S. states / Outside the U.S. |

### quality_issues (`outputs/quality_issues.csv`)
One row per flagged roster row: `check`, `sport`, `source_ref`, `name`, `detail`, and `status`
(`open`, or `resolved in person_overrides.csv`). The checks are explained in `outputs/data_quality_report.md`.

### career_review_queue (`outputs/career_review_queue.csv`)
Job titles the rules couldn't place (or that a quality check flagged), with the reason, the optional LLM
suggestion and confidence, and the reviewer's decision.

## Men's soccer pilot

### raw_alumni (as entered, nothing fixed)
| Column | Meaning |
|---|---|
| alumni_id | Row number in the source sheet |
| full_name | Player name |
| position | GK, D, MF or F |
| hometown | Hometown from the roster |
| grad_term | Graduation term as typed, such as `Summer 2018`, or `n/a` |
| degree_major | Degree or major |
| uin | University ID, or `NO MATCH` when the record match failed |
| personal_email / school_email | Two email fields, either may be blank |
| phone | Phone number in whatever format it was entered |
| instagram | Handle, sometimes with `@` |
| linkedin | Profile URL |
| job | Current role, as found on a public profile |
| location | Current city or country, or `?` if unknown |

### alumni_clean (built by sql/01_clean.sql)
| Column | Rule |
|---|---|
| grad_year | Last four digits of grad_term. `NULL` if none |
| uin | `NULL` when blank or `NO MATCH` |
| email | personal email, else school email |
| email_type | `personal` or `school` |
| phone | 10-digit US numbers formatted `(XXX) XXX-XXXX`. International numbers keep their format with `+` |
| instagram | Handle without `@` |
| category | Career field from category_lookup, or `Career not confirmed` |
| reachable | True if any of email, phone, Instagram or LinkedIn exists |

### category_lookup
One row per alumnus with a confirmed job: `alumni_id`, `full_name`, `category`.
Categories were assigned by reading each job title and choosing the closest of 12 fields.
