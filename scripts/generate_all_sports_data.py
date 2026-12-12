"""
Generates SYNTHETIC letterwinner records for all 15 FGCU sports.

The real workbook has former students' names, student IDs, emails and phone
numbers, so it stays private. This script builds fake people with the same
structure and the same kinds of problems the real file had, so the pipeline in
/pipeline has something realistic to clean:

  - every sport is its own sheet, with its own column order and header spelling
  - athletes who played two sports appear on two sheets, once spelled two ways
  - two different people who share a name
  - emails typed into the wrong column, phone numbers in many formats
  - placeholders like "NO MATCH", "?" and "n/a", and blank filler rows
  - LinkedIn profiles found with no job or location (inactive)
  - shared phone numbers and student IDs, letter counts that don't match seasons

Everything is made up: names come from short lists, emails use example.com
domains, and phone numbers use the 555-01xx range that is reserved for fiction.

Run from the repo root:
    python scripts/generate_all_sports_data.py

Writes:
    data/all_sports/raw/<SPORT>.csv          one file per sport sheet
    data/all_sports/person_overrides.csv     a reviewer's decisions on the two name problems (merge / split)
    data/all_sports/answer_key_careers.csv   the career group a reviewer would assign to each job
"""
import csv
import os
import random
import re

random.seed(4921)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "all_sports")
RAW = os.path.join(OUT, "raw")

# code, name, roster rows (same sizes as the real sheets), men's team, first season
SPORTS = [
    ("MSOC", "Men's soccer", 176, True, 2003), ("WSOC", "Women's soccer", 131, False, 2003),
    ("MXC", "Men's cross country", 86, True, 2003), ("WXC", "Women's cross country", 80, False, 2003),
    ("VB", "Volleyball", 99, False, 2003), ("MBB", "Men's basketball", 144, True, 2003),
    ("WBB", "Women's basketball", 134, False, 2003), ("SWIM", "Swimming & diving", 159, False, 2006),
    ("BASE", "Baseball", 316, True, 2003), ("SOFT", "Softball", 184, False, 2003),
    ("BVB", "Beach volleyball", 66, False, 2013), ("MGOLF", "Men's golf", 95, True, 2004),
    ("WGOLF", "Women's golf", 61, False, 2006), ("MTEN", "Men's tennis", 90, True, 2004),
    ("WTEN", "Women's tennis", 93, False, 2004),
]
SPORT = {s[0]: s for s in SPORTS}
TWO_SPORT = [("VB", "BVB", 28), ("WSOC", "WXC", 8), ("VB", "WBB", 4), ("VB", "SOFT", 3), ("MXC", "MBB", 2), ("WXC", "SWIM", 2)]
WINTER = {"MBB", "WBB", "SWIM"}          # seasons written as "2015-16"

MEN = ["Aaron", "Adrian", "Alex", "Andre", "Ben", "Blake", "Brandon", "Bryce", "Caleb", "Cameron", "Carlos", "Chase", "Chris",
       "Cole", "Connor", "Daniel", "Dante", "David", "Derek", "Diego", "Dylan", "Eli", "Eric", "Ethan", "Evan", "Felipe", "Gabe",
       "Grant", "Hunter", "Isaac", "Jack", "Jake", "Jalen", "Jordan", "Jose", "Josh", "Julian", "Kevin", "Kyle", "Liam", "Logan",
       "Lucas", "Luis", "Marcus", "Mason", "Mateo", "Matt", "Max", "Miles", "Nate", "Nick", "Noah", "Omar", "Owen", "Pablo",
       "Parker", "Reid", "Ryan", "Sam", "Sean", "Seth", "Theo", "Tommy", "Trey", "Tyler", "Victor", "Wes", "Zach"]
WOMEN = ["Abby", "Alexis", "Alyssa", "Amanda", "Amber", "Ana", "Ashley", "Bailey", "Bella", "Brianna", "Brooke", "Camila",
         "Carly", "Chloe", "Claire", "Dani", "Elena", "Ella", "Emily", "Emma", "Erin", "Gabby", "Grace", "Hailey", "Hannah",
         "Isabel", "Jade", "Jenna", "Jess", "Julia", "Kara", "Kate", "Kayla", "Kendall", "Kylie", "Lauren", "Leah", "Lena",
         "Lily", "Luisa", "Mackenzie", "Madison", "Maya", "Megan", "Mia", "Morgan", "Natalie", "Nina", "Olivia", "Paige", "Rachel",
         "Reagan", "Riley", "Sara", "Savannah", "Sofia", "Sydney", "Taylor", "Tessa", "Tori", "Valentina", "Zoe"]
LAST = ["Abbott", "Acosta", "Alvarez", "Baker", "Bennett", "Brandt", "Brooks", "Bryant", "Caldwell", "Carter", "Castillo",
        "Chen", "Coleman", "Collins", "Cruz", "Dalton", "Diaz", "Dixon", "Duarte", "Ellis", "Evans", "Fischer", "Fleming",
        "Flores", "Foster", "Garcia", "Gibson", "Gomez", "Grant", "Griffin", "Hale", "Hansen", "Harper", "Hayes", "Herrera",
        "Holland", "Hughes", "Ibarra", "Jansen", "Jensen", "Jordan", "Keller", "Kim", "Klein", "Lambert", "Larsen", "Lopez",
        "Lowe", "Marsh", "Martin", "Medina", "Meyer", "Miller", "Molina", "Moreno", "Murphy", "Nash", "Nguyen", "Novak",
        "Ortiz", "Owens", "Patel", "Perez", "Porter", "Quinn", "Ramos", "Reed", "Reyes", "Rios", "Rivera", "Rojas", "Russo",
        "Sanders", "Santos", "Schmidt", "Shaw", "Silva", "Sims", "Soto", "Stone", "Sullivan", "Tate", "Torres", "Tucker",
        "Vargas", "Vega", "Wagner", "Walsh", "Ward", "Weber", "Wells", "West", "Wolfe", "Young", "Zimmer"]
MAJORS = ["Management", "Marketing", "Finance", "Accounting", "Communication", "Exercise Science", "Psychology", "Biology",
          "Nursing", "Criminal Justice", "Computer Science", "Civil Engineering", "Integrated Studies", "Hospitality Management",
          "Health Science", "Economics", "Elementary Education", "Supply Chain Management"]
US_TOWNS = ["Naples, FL", "Fort Myers, FL", "Tampa, FL", "Orlando, FL", "Miami, FL", "Jacksonville, FL", "Atlanta, GA",
            "Charlotte, NC", "Nashville, TN", "Columbus, OH", "Chicago, IL", "Dallas, TX", "Austin, TX", "Denver, CO",
            "Indianapolis, IN", "St. Louis, MO", "Pittsburgh, PA", "Minneapolis, MN", "Louisville, KY", "Raleigh, NC"]
ABROAD_TOWNS = ["Toronto, Canada", "Vancouver, Canada", "Berlin, Germany", "Munich, Germany", "Sydney, Australia",
                "Lyon, France", "Copenhagen, Denmark", "Stockholm, Sweden", "Madrid, Spain", "Sao Paulo, Brazil",
                "London, England", "Amsterdam, Netherlands", "Bogota, Colombia", "Riga, Latvia", "Athens, Greece"]

# ---------------------------------------------------------------- jobs
PREFIX = ["Northwind", "Brightline", "Harbor", "Gulfview", "Pinecrest", "Bluewater", "Redwood", "Lakeside", "Palmetto",
          "Cypress", "Sunline", "Keystone", "Seabreeze", "Evergreen", "Atlas", "Meridian", "Ironwood", "Silverleaf", "Oakridge",
          "Clearwater", "Summit", "Granite", "Riverbend", "Sandpiper", "Mangrove", "Coral", "Westbrook", "Highland", "Crescent",
          "Beacon", "Tidewater", "Magnolia", "Lighthouse", "Bayside", "Pelican", "Juniper", "Orchard", "Falcon", "Horizon", "Willow"]
SUFFIX = ["Logistics", "Health", "& Co", "Realty", "Engineering Group", "Medical", "Analytics", "Insurance", "Hotels", "Bank",
          "Software", "Energy", "Builders", "Media", "Foods", "Freight", "Consulting", "Capital", "Wealth", "Devices"]
COMPANIES = [f"{a} {b}" for a in PREFIX for b in SUFFIX]          # 800 made-up companies, so few repeat by chance
REPEAT = {"SAL": "Northwind Logistics", "FIN": "Silverleaf Wealth", "HLT": "Gulf Coast Health", "COA": "FGCU Athletics"}
CITIES = ["Gulf Coast", "Bay City", "Palm City", "Riverside", "Port Royal", "Cedar Falls", "Lake City", "Seaside", "Kingsport",
          "Ashford", "Brookhaven", "Fairview", "Granton", "Hollow Creek", "Marlow", "Northgate", "Oakdale", "Pine Ridge"]
MASCOTS = ["Mariners", "Sharks", "Pelicans", "Rays", "Tarpons", "Hammerheads", "Stingrays", "Herons", "Ospreys", "FC", "United"]
TEAMS = [f"{c} {m}" for c in CITIES for m in MASCOTS]
SCHOOLS = [f"{c} {k}" for c in CITIES for k in ("High School", "Academy", "Middle School")] + ["Coastal University", "State College of Florida"]

TITLES = {  # group -> job title patterns ({c} company, {t} team, {s} school)
    "SAL": ["Account Executive at {c}", "Territory Manager - {c}", "Sales Representative", "Business Development Representative @ {c}",
            "Senior Account Executive | {c}", "Customer Success Manager at {c}", "Medical Device Sales Rep at {c}",
            "Regional Sales Manager", "Inside Sales at {c}", "Logistics Account Executive at {c}"],
    "FIN": ["Financial Advisor at {c}", "Staff Accountant", "Tax Associate at {c}", "Senior Financial Analyst - {c}",
            "Wealth Management Associate", "Credit Analyst at {c}", "Insurance Agent", "CPA", "Mortgage Loan Officer",
            "Audit Senior at {c}"],
    "BIZ": ["Operations Manager at {c}", "Project Manager", "General Manager", "Business Analyst at {c}", "Consultant at {c}",
            "Logistics Coordinator", "Executive Assistant", "Office Manager at {c}", "Supply Chain Analyst", "Chief Operating Officer"],
    "HRR": ["Recruiter at {c}", "Talent Acquisition Specialist", "HR Generalist", "People Operations Coordinator",
            "Technical Recruiter @ {c}"],
    "HLT": ["Registered Nurse", "Physical Therapist at {c}", "Physician Assistant", "Occupational Therapist", "Dental Assistant",
            "Medical Assistant at {c}", "Clinical Lab Technologist", "Doctor of Chiropractic", "Athletic Trainer at {c}",
            "Resident Physician"],
    "COA": ["Assistant Coach at {s}", "Head Volleyball Coach at {s}", "Strength and Conditioning Coach", "Personal Trainer",
            "Golf Professional at {c}", "Youth Soccer Coach", "Tennis Pro", "Pilates Instructor", "Director of Golf",
            "Performance Coach"],
    "PRO": ["Professional Soccer Player at {t}", "Professional Basketball Player", "Professional Baseball Player - {t}",
            "Pro Beach Volleyball Player", "Professional Golfer", "Footballer at {t}"],
    "SPB": ["Assistant Athletic Director", "Director of Operations, {t}", "Scout - {t}", "Account Executive at {t}",
            "Sports Information Director", "Player Agent", "Broadcast Analyst", "Ticket Sales Representative at {t}"],
    "RE": ["Real Estate Agent", "Realtor at {c}", "Property Manager", "Commercial Real Estate Associate at {c}",
           "Construction Project Manager", "General Contractor", "Leasing Consultant"],
    "MKT": ["Marketing Coordinator at {c}", "Social Media Manager", "Content Creator", "Graphic Designer",
            "Digital Marketing Specialist", "Videographer", "Communications Manager", "Brand Manager at {c}"],
    "HOS": ["Restaurant General Manager", "Hotel Operations Supervisor at {c}", "Event Coordinator", "Store Manager at {c}",
            "Server", "Flight Attendant", "Retail Sales Associate", "Bartender"],
    "EDU": ["High School Teacher", "Elementary School Teacher", "Academic Advisor at {s}", "Admissions Counselor",
            "Professor at {s}", "Substitute Teacher", "School Counselor"],
    "LAW": ["Attorney at {c}", "Paralegal", "Police Officer", "Firefighter/EMT", "Probation Officer",
            "Policy Analyst, City of Fort Myers", "US Army Officer"],
    "TEC": ["Software Engineer at {c}", "Data Analyst", "Civil Engineer", "IT Support Specialist", "Data Scientist at {c}",
            "Mechanical Engineer", "Cybersecurity Analyst"],
    "GRD": ["Graduate Student at {s}", "JD Candidate", "PA Student", "PhD Candidate", "MBA Candidate at {s}", "Medical Student"],
}
# same mix as the real results (people with a known job, all sports)
WEIGHTS = {"SAL": 90, "FIN": 87, "BIZ": 70, "COA": 55, "HLT": 53, "PRO": 44, "RE": 40, "MKT": 39, "HOS": 38,
           "EDU": 27, "LAW": 27, "SPB": 26, "TEC": 23, "HRR": 20, "GRD": 20}
TILT = {  # sport-specific leanings seen in the real data
    "BASE": {"SAL": 2.2}, "WBB": {"COA": 3.0}, "MGOLF": {"FIN": 2.2, "COA": 1.5}, "WSOC": {"PRO": 2.5, "HLT": 1.5},
    "MSOC": {"PRO": 2.4, "SAL": 1.3}, "MBB": {"PRO": 2.5}, "SOFT": {"HLT": 2.2, "EDU": 2.5}, "SWIM": {"HLT": 2.0, "MKT": 2.0},
    "MTEN": {"FIN": 1.8, "COA": 2.0}, "WTEN": {"FIN": 2.0, "MKT": 1.5}, "WGOLF": {"COA": 2.5}, "MXC": {"TEC": 2.0, "LAW": 2.0},
}
TRICKY = [  # titles a reviewer has to read closely: (title, group, owner, sports)
    ("Analyst", "BIZ", False, False), ("Athlete | Content Creator", "PRO", False, True),
    ("Owner, {n}", "BIZ", True, False), ("Founder & CEO of {n}", "BIZ", True, False),
    ("Co-founder at {n} / Sales Consultant", "BIZ", True, False), ("Real Estate Agent | Assistant Coach", "RE", False, True),
    ("Teacher / Head Volleyball Coach", "EDU", False, True), ("Sales Rep at {t}", "SPB", False, True),
    ("Associate at {c}", "FIN", False, False), ("Coordinator", "BIZ", False, False),
]
NEUTRAL = ["Atlas Group", "Summit Ventures", "Bluefin Holdings", "Keystone Partners", "Harbor & Co"]   # names that don't hint at a field
# how people really write titles on LinkedIn; the rules don't know these, so they go to review
ABBREVIATIONS = {"Senior Account Executive": "Sr. AE", "Account Executive": "AE", "Registered Nurse": "RN, BSN",
                 "Physical Therapist": "DPT", "Software Engineer": "SWE II", "Financial Advisor": "Fin. Advisor",
                 "Business Development Representative": "BDR", "Customer Success Manager": "CSM",
                 "Talent Acquisition Specialist": "TA Specialist", "Project Manager": "PM", "Operations Manager": "Ops Manager",
                 "Physician Assistant": "PA-C", "Digital Marketing Specialist": "Digital Specialist",
                 "Executive Assistant": "EA to the CEO", "Strength and Conditioning Coach": "S&C Coach"}
OWNER_TITLES = [("Owner, {n}", "BIZ"), ("Founder & CEO of {n}", "BIZ"), ("Business Owner", "BIZ"),
                ("Broker/Owner at Gulfview Realty", "RE"), ("Owner, Coastal Fitness Studio", "COA"), ("Founder, Seabreeze Media", "MKT")]

# ---------------------------------------------------------------- places
SWFL = ["Fort Myers, FL", "Ft Myers", "Fort Myers, Florida", "Naples", "Naples, FL", "Cape Coral", "Estero, Florida",
        "Bonita Springs", "SWFL", "Punta Gorda, FL"]
REST_FL = ["Tampa", "Tampa, Florida", "St. Petersburg", "Sarasota, FL", "Clearwater", "Bradenton, Florida", "Orlando",
           "Orlando, Florida", "Winter Park, FL", "Oviedo, FL", "Miami", "Miami, Florida", "Fort Lauderdale, FL", "Boca Raton",
           "West Palm Beach", "Jacksonville", "Jacksonville, Florida", "St Augustine, FL", "Gainesville, FL", "Pensacola",
           "Tallahassee, Florida", "Daytona Beach, FL", "Florida"]
US = {"North Carolina": ["Charlotte, NC", "Raleigh, North Carolina", "Durham, NC"], "Texas": ["Austin, Texas", "Dallas", "Houston, TX"],
      "California": ["Los Angeles", "San Diego, California", "San Francisco, CA"], "Georgia": ["Atlanta", "Atlanta, Georgia", "Savannah, GA"],
      "Tennessee": ["Nashville, TN", "Knoxville"], "New York": ["New York", "NYC", "Brooklyn, NY"], "Illinois": ["Chicago", "Chicago, IL"],
      "Minnesota": ["Minneapolis", "St Paul, Minnesota"], "Ohio": ["Columbus, Ohio", "Cincinnati"], "Pennsylvania": ["Pittsburgh", "Philadelphia, PA"],
      "Indiana": ["Indianapolis"], "Missouri": ["St Louis, Missouri"], "Colorado": ["Denver"], "Arizona": ["Phoenix, AZ"],
      "Massachusetts": ["Boston"], "Virginia": ["Arlington, Virginia"], "South Carolina": ["Charleston, SC"], "Michigan": ["Detroit, Michigan"],
      "Washington": ["Seattle, WA"], "Kentucky": ["Louisville, Kentucky"]}
US_W = {"North Carolina": 22, "Texas": 18, "California": 17, "Georgia": 16, "Tennessee": 14, "New York": 11, "Illinois": 10,
        "Minnesota": 9, "Ohio": 9, "Pennsylvania": 8, "Indiana": 7, "Missouri": 7, "Colorado": 6, "Arizona": 5, "Massachusetts": 5,
        "Virginia": 5, "South Carolina": 5, "Michigan": 4, "Washington": 3, "Kentucky": 3}
ABROAD = {"Canada": ["Canada", "Toronto, Ontario, Canada"], "Germany": ["Germany", "Berlin, Germany"], "Australia": ["Australia", "Sydney, Australia"],
          "France": ["France", "Paris, France"], "Denmark": ["Denmark"], "United Kingdom": ["United Kingdom", "London, England"],
          "Brazil": ["Brazil"], "Sweden": ["Sweden"], "Spain": ["Spain", "Barcelona, Spain"], "Netherlands": ["Netherlands"],
          "Switzerland": ["Switzerland"], "Mexico": ["Mexico City"], "Italy": ["Italy"], "Japan": ["Tokyo, Japan"], "Colombia": ["Colombia"]}
AB_W = {"Canada": 18, "Germany": 8, "Australia": 7, "France": 7, "Denmark": 6, "United Kingdom": 6, "Brazil": 5, "Sweden": 5,
        "Spain": 4, "Netherlands": 3, "Switzerland": 3, "Mexico": 3, "Italy": 2, "Japan": 2, "Colombia": 2}

AREA = ["239", "305", "407", "813", "904", "561", "954", "941", "312", "404", "512", "704", "615", "617", "212", "614",
        "201", "202", "203", "205", "206", "210", "214", "216", "224", "248", "251", "252", "267", "270", "281", "303",
        "310", "314", "317", "321", "336", "352", "386", "402", "412", "414", "415", "423", "440", "469", "502", "504",
        "513", "571", "601", "602", "609", "612", "616", "630", "646", "678", "702", "713", "727", "754", "757", "772"]
PHONE_POOL = random.sample([(a, n) for a in AREA for n in range(100)], 2500)   # every number is used once
UIN_POOL = random.sample(range(810000000, 820000000), 2500)


def pick(weights):
    keys = list(weights)
    return random.choices(keys, [weights[k] for k in keys])[0]


def phone_number():
    a, n = PHONE_POOL.pop()
    d = f"{a}55501{n:02d}"
    style = random.choice(["plain", "paren", "dash", "dot", "intl"])
    if style == "plain":
        return d
    if style == "paren":
        return f"({d[:3]}) {d[3:6]}-{d[6:]}"
    if style == "dash":
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    if style == "dot":
        return f"{d[:3]}.{d[3:6]}.{d[6:]}"
    return f"+1 {d[:3]} {d[3:6]} {d[6:]}"


def fill(pattern):
    return pattern.format(c=random.choice(COMPANIES), t=random.choice(TEAMS), s=random.choice(SCHOOLS), n=random.choice(NEUTRAL))


# ---------------------------------------------------------------- people
used_names = set()


def new_name(female):
    while True:
        first, last = random.choice(WOMEN if female else MEN), random.choice(LAST)
        if (first, last) not in used_names:
            used_names.add((first, last))
            return first, last


people = []
for a, b, n in TWO_SPORT:
    for _ in range(n):
        people.append({"sports": [a, b]})
for code, _, rows, men, _ in SPORTS:
    taken = sum(1 for p in people if code in p["sports"])
    for _ in range(rows - taken):
        people.append({"sports": [code]})
random.shuffle(people)

for i, p in enumerate(people, start=1):
    p["id"] = i
    female = not SPORT[p["sports"][0]][3]
    p["first"], p["last"] = new_name(female)
    start = max(SPORT[s][4] for s in p["sports"])
    p["last_season"] = random.randint(start, 2026)
    p["n_seasons"] = random.choices([1, 2, 3, 4], [20, 25, 25, 30])[0]
    p["current"] = p["last_season"] >= 2026 and random.random() < 0.3
    era_contact = 0.46 if p["last_season"] < 2010 else (0.70 if p["last_season"] < 2020 else 0.73)
    p["international"] = random.random() < 0.18
    p["hometown"] = random.choice(ABROAD_TOWNS if p["international"] else US_TOWNS)
    # contact on file
    p["reach"] = random.random() < era_contact
    p["linkedin"] = p["phone"] = p["email"] = False
    if p["reach"]:
        if random.random() < 0.72:                      # phone or personal email
            p["phone"] = random.random() < 0.84
            p["email"] = (not p["phone"]) or random.random() < 0.6
            p["linkedin"] = random.random() < 0.53
        else:                                            # LinkedIn only
            p["linkedin"] = True
    p["inactive_li"] = p["linkedin"] and not p["phone"] and not p["email"] and random.random() < 0.15
    p["school_email"] = p["last_season"] >= 2007 and random.random() < 0.3
    # career
    p["job"] = None
    if p["current"] and random.random() < 0.5:
        p["job"], p["truth"] = "FGCU Student", ("STU", False, False)
    elif (p["linkedin"] and not p["inactive_li"] and random.random() < 0.92) or (p["reach"] and not p["linkedin"] and random.random() < 0.03):
        r = random.random()
        if r < 0.05:
            title, g, own, sp = random.choice(TRICKY)
            p["job"], p["truth"] = fill(title), (g, own, sp)
        elif r < 0.08:
            title, g = random.choice(OWNER_TITLES)
            p["job"], p["truth"] = fill(title), (g, True, g == "COA")
        elif r < 0.085:
            p["job"], p["truth"] = random.choice(["Open to new opportunities", "Leadership | Teamwork | Growth"]), ("UNK", False, False)
        else:
            w = dict(WEIGHTS)
            for k, m in TILT.get(p["sports"][0], {}).items():
                w[k] = w[k] * m
            g = pick(w)
            title = fill(random.choice(TITLES[g]))
            if g in REPEAT and random.random() < 0.06:   # a few employers show up again and again
                role = re.split(r" at | @ | - | \| |, ", random.choice(TITLES[g]))[0]
                title = f"{role} at {REPEAT[g]}"
            for full, short in ABBREVIATIONS.items():
                if full in title and random.random() < 0.3:
                    title = title.replace(full, short)
                    break
            p["job"], p["truth"] = title, (g, False, g in ("PRO", "COA", "SPB"))
    # where they live
    p["location"] = None
    if p["job"] and p["truth"][0] != "STU" and random.random() < 0.96:
        if random.random() < 0.01:
            p["location"] = "?"
        elif p["international"] and random.random() < 0.55:
            c = pick(AB_W)
            p["location"] = random.choice(ABROAD[c])
        else:
            r = random.random()
            if r < 0.22:
                p["location"] = random.choice(SWFL)
            elif r < 0.61:
                p["location"] = random.choice(REST_FL)
            elif r < 0.95:
                p["location"] = random.choice(US[pick(US_W)])
            else:
                p["location"] = random.choice(ABROAD[pick(AB_W)])
    # identifiers
    p["uin"] = str(UIN_POOL.pop())
    if random.random() < 0.02:
        p["uin"] = random.choice(["NO MATCH", "CHECK MANUALLY"])
    if p["current"]:
        p["grad"] = random.choice(["Spring 2027", "Fall 2027", "Spring 2028", "Still enrolled"])
    else:
        na = 0.35 if p["last_season"] < 2010 else (0.15 if p["last_season"] < 2020 else 0.08)
        year = p["last_season"] + random.choice([0, 0, 0, 1, 1, 2])
        p["grad"] = "n/a" if random.random() < na else f"{random.choice(['Spring', 'Summer', 'Fall'])} {min(year, 2026)}"
    p["major"] = random.choice(MAJORS)
    if random.random() < 0.01:
        p["hometown"] = "Not on roster"
    slug = f"{p['first']}.{p['last']}".lower()
    p["personal_email"] = f"{slug}{random.randint(1, 99)}@{random.choice(['example.com', 'example.org', 'example.net'])}" if p["email"] else None
    p["school_email_addr"] = f"{p['first'][0].lower()}{p['last'].lower()}{random.randint(10, 99)}@eagle.example.edu" if p["school_email"] else None
    p["phone_number"] = phone_number() if p["phone"] else None
    p["linkedin_url"] = f"https://www.linkedin.com/in/{p['first']}-{p['last']}-demo-{random.randint(10000, 99999)}/".lower() if p["linkedin"] else None

# ---------------------------------------------------------------- planted problems (each one is found by pipeline/quality.py)
singles = [p for p in people if len(p["sports"]) == 1]
# 1) the same person spelled two ways on two sheets
twin = next(p for p in people if p["sports"] == ["WSOC", "WXC"])
twin["first"], twin["alt_first"] = "Kelli", "Keli"
# 2) two different people with the same name
namesake_1 = next(p for p in singles if p["sports"] == ["SOFT"] and p["last_season"] < 2012)
namesake_2 = next(p for p in singles if p["sports"] == ["WTEN"] and p["last_season"] > 2018)
namesake_2["first"], namesake_2["last"] = namesake_1["first"], namesake_1["last"]
# 3) two baseball players with the same phone number
base = [p for p in singles if p["sports"] == ["BASE"] and p["phone_number"]]
base[1]["phone_number"] = base[0]["phone_number"]
# 4) two different people with the same student ID
with_uin = [p for p in singles if p["uin"].isdigit()]
for x, y in [(with_uin[3], with_uin[40]), (with_uin[77], with_uin[150])]:
    y["uin"] = x["uin"]
# 5) emails in the wrong column
pe = [p for p in people if p["personal_email"] and not p["school_email_addr"]]
for p in pe[:4]:
    p["swap_personal"] = True
se = [p for p in people if p["school_email_addr"] and not p["personal_email"]]
for p in se[:3]:
    p["swap_school"] = True
# 6) a job headline pasted into the wrong row (no LinkedIn, no location)
src = next(p for p in people if p["job"] and p.get("truth", ("",))[0] == "BIZ" and len(p["job"]) > 25)
dst = next(p for p in singles if not p["reach"] and not p["job"] and p is not src)
dst["job"], dst["truth"], dst["pasted"] = src["job"], ("EXC", False, False), True
# 7) letter counts that don't match the seasons listed
for p in random.sample(singles, 6):
    p["letters_off"] = True
# 8) two phone numbers in one cell (not the two baseball players above, so their match stays exact)
for p in [p for p in people if p["phone_number"] and p is not base[0] and p is not base[1]][10:13]:
    a, n = PHONE_POOL.pop()
    p["phone_number"] = f"{p['phone_number']} / ({a}) 555-01{n:02d}"

# ---------------------------------------------------------------- write one CSV per sport sheet
BASE_COLS = ["First Name", "Last Name", "Full Name", "Year 1", "Year 2", "Year 3", "Year 4", "No. of Letters", "Grad Yr",
             "Degree/Major", "UIN", "Hometown", "LinkedIn", "Job", "Location", "Email", "School Email", "Phone"]
HEADER_VARIANTS = {"Job": ["Job", "Job ", "Job"], "Email": ["Email", "Personal Email"], "Phone": ["Phone", "Phone #"],
                   "Grad Yr": ["Grad Yr", "Grad Year"], "Degree/Major": ["Degree/Major", "Major"], "LinkedIn": ["LinkedIn", "Linkedin"]}


def season_label(code, year):
    return f"{year - 1}-{str(year)[-2:]}" if code in WINTER else str(year)


os.makedirs(RAW, exist_ok=True)
answer_key = []
for code, name, rows, _, _ in SPORTS:
    cols = BASE_COLS[:]
    contact = cols[12:]
    random.shuffle(contact)                        # each sheet orders its contact block differently
    cols = cols[:12] + contact
    header = [random.choice(HEADER_VARIANTS.get(c, [c])) for c in cols]
    roster = sorted([p for p in people if code in p["sports"]], key=lambda p: (p["last"], p["first"]))
    out = []
    for p in roster:
        first = p.get("alt_first", p["first"]) if (code == p["sports"][1] if len(p["sports"]) > 1 else False) else p["first"]
        years = [season_label(code, y) for y in range(p["last_season"] - p["n_seasons"] + 1, p["last_season"] + 1)]
        letters = len(years) + (1 if p.get("letters_off") else 0)
        email, school = p["personal_email"], p["school_email_addr"]
        if p.get("swap_personal"):
            email, school = None, email
        if p.get("swap_school"):
            email, school = school, None
        li, job, loc = p["linkedin_url"], p["job"], p["location"]
        if p["inactive_li"]:
            job = loc = None
        rec = {"First Name": first, "Last Name": p["last"], "Full Name": f"{first} {p['last']}", "No. of Letters": letters,
               "Grad Yr": p["grad"], "Degree/Major": p["major"], "UIN": p["uin"], "Hometown": p["hometown"],
               "LinkedIn": li, "Job": job, "Location": loc, "Email": email, "School Email": school, "Phone": p["phone_number"]}
        for k, y in enumerate(years[:4]):
            rec[f"Year {k + 1}"] = y
        out.append(rec)
    for _ in range(random.randint(2, 5)):              # blank filler rows at the bottom, like the real sheets
        out.append({"Full Name": " ", "No. of Letters": 0})
    with open(os.path.join(RAW, f"{code}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, rec in enumerate(out, start=2):          # row 1 is the header, like a spreadsheet
            w.writerow(["" if rec.get(c) is None else rec.get(c) for c in cols])
            src_p = roster[i - 2] if i - 2 < len(roster) else None
            if src_p and src_p["job"] and rec.get("Job"):
                g, own, sp = src_p["truth"]
                answer_key.append({"source_ref": f"{code}:{i}", "job": rec["Job"], "group": g,
                                   "owns_business": int(own), "in_sports": int(sp)})

# the reviewer's decisions on the two name problems the pipeline flags (refs are sheet:row)
def ref_of(person, code):
    roster = sorted([p for p in people if code in p["sports"]], key=lambda p: (p["last"], p["first"]))
    return f"{code}:{roster.index(person) + 2}"


with open(os.path.join(OUT, "person_overrides.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["action", "source_ref", "target_ref", "note"])
    w.writerow(["merge", ref_of(twin, twin["sports"][1]), ref_of(twin, twin["sports"][0]),
                f"{twin['alt_first']} and {twin['first']} {twin['last']} are the same athlete (same student ID)"])
    w.writerow(["split", ref_of(namesake_2, "WTEN"), "",
                f"Two different people named {namesake_2['first']} {namesake_2['last']} (different student IDs and years)"])

with open(os.path.join(OUT, "answer_key_careers.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["source_ref", "job", "group", "owns_business", "in_sports"])
    w.writeheader()
    w.writerows(answer_key)

print(f"wrote {len(SPORTS)} sheets, {sum(s[2] for s in SPORTS)} roster rows, {len(people)} people, "
      f"{len(answer_key)} job entries in the answer key")
