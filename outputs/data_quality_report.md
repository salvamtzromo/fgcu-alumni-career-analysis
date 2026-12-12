# Data quality report

Checked 1,914 roster rows. Nothing is changed automatically; each item needs a person to look at it.
4 rows were already reviewed and decided in `data/all_sports/person_overrides.csv`.

| Check | What it means | Rows |
|---|---|---:|
| `possible_same_person` | Similar names on two sheets; may be one athlete spelled two ways | 2 |
| `same_name_different_people` | One name on two sheets with different student IDs; may be two people | 2 |
| `shared_phone` | Two different people have the same phone number | 2 |
| `shared_student_id` | Two different people have the same student ID | 4 |
| `personal_email_in_school_column` | A personal email was typed in the School Email column | 4 |
| `school_email_in_personal_column` | A school email was typed in the Email column | 3 |
| `id_not_found` | Student ID could not be matched to school records | 37 |
| `inactive_linkedin` | LinkedIn found, but no job or location on it | 99 |
| `letters_vs_seasons` | Number of letters doesn't match the seasons listed | 6 |
| `pasted_job` | Same job headline as another person, with no LinkedIn or location; may be pasted into the wrong row | 1 |
| `two_phone_numbers` | Two phone numbers in one cell | 3 |
| `placeholder_value` | A placeholder like '?' or 'n/a' instead of a blank | 21 |
| `location_not_understood` | Location text the pipeline couldn't place | 0 |

## Examples

**possible_same_person**
- Women's soccer row 55: Kelli Harper (Kelli Harper / Keli Harper: Similar names on two sheets with the same student ID)
- Women's cross country row 32: Keli Harper (Kelli Harper / Keli Harper: Similar names on two sheets with the same student ID)

**same_name_different_people**
- Softball row 107: Kate Owens (Same name on two sheets, but different student IDs)
- Women's tennis row 61: Kate Owens (Same name on two sheets, but different student IDs)

**shared_phone**
- Baseball row 44: Brandon Castillo (Same phone number as another person)
- Baseball row 237: Isaac Sanders (Same phone number as another person)

**shared_student_id**
- Men's golf row 22: Jalen Fischer (Same student ID as another person)
- Men's tennis row 46: Alex Keller (Same student ID as another person)
- Swimming & diving row 142: Tori Tate (Same student ID as another person)

**personal_email_in_school_column**
- Men's golf row 5: Mateo Baker (Move it to the Email column)
- Men's soccer row 76: Zach Jordan (Move it to the Email column)
- Men's soccer row 159: Ben Walsh (Move it to the Email column)

**school_email_in_personal_column**
- Men's golf row 22: Jalen Fischer (@eagle.example.edu address; move it to School Email)
- Men's cross country row 64: David Rojas (@eagle.example.edu address; move it to School Email)
- Softball row 80: Emily Klein (@eagle.example.edu address; move it to School Email)

**id_not_found**
- Baseball row 64: Jalen Diaz (CHECK MANUALLY)
- Baseball row 77: Omar Evans (CHECK MANUALLY)
- Baseball row 87: Reid Garcia (CHECK MANUALLY)

**inactive_linkedin**
- Baseball row 37: Parker Brooks (Profile found, but it looks old or inactive)
- Baseball row 84: Wes Foster (Profile found, but it looks old or inactive)
- Baseball row 90: Dylan Gibson (Profile found, but it looks old or inactive)

**letters_vs_seasons**
- Baseball row 128: Isaac Keller (4 letters, 3 seasons listed)
- Men's soccer row 163: Logan Ward (4 letters, 3 seasons listed)
- Softball row 164: Brianna Walsh (4 letters, 3 seasons listed)

**pasted_job**
- Softball row 107: Kate Owens (Consultant at Seabreeze Analytics)

**two_phone_numbers**
- Men's golf row 73: Ben Reyes (+1 440 555 0100 / (757) 555-0156)
- Men's soccer row 154: David Vargas (314.555.0119 / (772) 555-0105)
- Volleyball row 91: Hannah Soto ((612) 555-0164 / (414) 555-0193)

**placeholder_value**
- Baseball row 60: Matt Dalton (hometown = 'Not on roster')
- Baseball row 122: Chris Jansen (location = '?')
- Baseball row 186: Jordan Nash (hometown = 'Not on roster')
