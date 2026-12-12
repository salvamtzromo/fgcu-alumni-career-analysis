"""Step 5: sort job titles into career groups.

The rules read the first role in a title ("Real Estate Agent | Assistant Coach"
counts as real estate) and try the groups in a fixed order, so a sales job at a
pro team counts as sports business, and an athletic trainer counts as healthcare.

Anything the rules can't place confidently goes to a review queue for a person
to decide (pipeline/llm_classify.py can suggest an answer first). In the real
project that review was done by hand; here the decisions come from
data/all_sports/answer_key_careers.csv, which is also used to measure the rules.
"""
import re
from collections import Counter

GROUPS = {
    "SAL": "Sales", "FIN": "Finance & insurance", "BIZ": "Business & operations", "HLT": "Healthcare & science",
    "COA": "Coaching & fitness", "PRO": "Playing pro sports", "RE": "Real estate & construction",
    "MKT": "Marketing & media", "HOS": "Hospitality & retail", "EDU": "Education", "LAW": "Law & government",
    "SPB": "Sports business & media", "TEC": "Engineering & tech", "HRR": "HR & recruiting",
}
NOT_COUNTED = {"GRD": "Grad school or other study", "STU": "Current student", "UNK": "Headline doesn't name a job",
               "EXC": "Looks pasted from another row"}

# How to recognize a sports organization in a title. In the real project this was a list of the
# pro teams, leagues and athletic departments that showed up; the demo teams all end in a mascot.
SPORTS_ORGS = r"\b(mariners|sharks|pelicans|rays|tarpons|hammerheads|stingrays|herons|ospreys|fc|united)\b"

RULES = [  # (group, where to look, pattern) -- the first match wins
    # "role" looks only at the job itself ("Data Scientist" in "Data Scientist at Palmetto Bank"),
    # so an employer's name can't decide the group. Sports business is the exception: working
    # for a team or league counts, whatever the job, so it looks at the whole entry.
    ("STU", "entry", r"\bfgcu student\b|\bstudent-athlete\b"),
    ("GRD", "role", r"\b(graduate student|ph\.?d\.? (candidate|student)|jd candidate|j\.d\. candidate|mba candidate|medical student|pa student)\b"),
    ("PRO", "role", r"\b(professional|pro)\s+(soccer|basketball|baseball|beach volleyball|volleyball|golfer|athlete|tennis)\b|\bfootballer\b|^athlete\b"),
    ("HLT", "role", r"\b(nurse|therapist|physician|doctor|chiropract\w*|dental|medical assistant|technologist|athletic trainer|resident physician|pharmac\w*|veterinar\w*)\b"),
    ("COA", "role", r"\b(coach|coaching|personal trainer|trainer|instructor|golf professional|tennis pro|director of golf|pilates|fitness)\b"),
    ("SPB", "entry", r"\b(athletic director|athletics department|scout|player agent|sports agent|sports information|broadcast\w*|ticket sales)\b|" + SPORTS_ORGS),
    ("HOS", "role", r"\bretail\b"),
    ("SAL", "role", r"\b(sales|account executive|territory manager|business development|customer success|account manager)\b"),
    ("HRR", "role", r"\b(recruit\w*|talent acquisition|hr generalist|human resources|people operations)\b"),
    ("FIN", "role", r"\b(financial|accountant|accounting|tax|wealth|credit analyst|insurance|cpa|mortgage|loan officer|audit\w*|actuar\w*|bank\w*)\b"),
    ("RE", "role", r"\b(real estate|realtor|realty|property manager|construction|contractor|leasing|broker)\b"),
    ("MKT", "role", r"\b(marketing|social media|content creator|graphic design\w*|videographer|communications|brand manager|media)\b"),
    ("EDU", "role", r"\b(teacher|academic advisor|admissions|professor|school counselor|principal)\b"),
    ("LAW", "role", r"\b(attorney|lawyer|paralegal|police|firefighter|emt|probation|policy|army|navy|military|sheriff)\b"),
    ("TEC", "role", r"\b(software|engineer|data analyst|data scientist|it support|cyber\w*|developer)\b"),
    ("HOS", "role", r"\b(restaurant|hotel|event|store manager|server|flight attendant|bartender|hospitality)\b"),
    ("BIZ", "role", r"\b(operations|project manager|general manager|business analyst|consultant|logistics|executive assistant|office manager|supply chain|chief operating officer|director)\b"),
]
RULES = [(g, where, re.compile(p, re.I)) for g, where, p in RULES]
OWNER = re.compile(r"\b(owner|founder|co-?founder)\b", re.I)
SPORTS_WORDS = re.compile(r"\b(coach\w*|athletic\w*|sports?|fitness|volleyball|soccer|basketball|baseball|softball|golf|tennis)\b|" + SPORTS_ORGS, re.I)


def roles(title):
    """'Real Estate Agent | Assistant Coach' -> ['Real Estate Agent', 'Assistant Coach']."""
    return [r.strip() for r in re.split(r"\s[|/]\s", title) if r.strip()]


def split_role(entry):
    """'Data Scientist at Palmetto Bank' -> ('Data Scientist', 'Palmetto Bank')."""
    parts = re.split(r"\s(?:at|@|of)\s|\s[-\u2013]\s|,\s", entry, maxsplit=1) if OWNER.search(entry) else \
        re.split(r"\s(?:at|@)\s|\s[-\u2013]\s|,\s", entry, maxsplit=1)
    return parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")


def match(entry):
    role, _ = split_role(entry)
    return next((g for g, where, rx in RULES if rx.search(role if where == "role" else entry)), None)


def classify(title):
    """Return (group code or None, 'auto' or 'review', owns_business, in_sports) for one job title.

    The first role listed decides. If it only names an employer ("Bluefin Holdings | Enterprise Sales
    Executive"), the next role is read. An owner or founder whose job doesn't say the field
    is placed by the business name if it has one, otherwise in Business & operations.
    Titles that never say what the job is ("Analyst", "Associate at ...") go to review.
    """
    parts = roles(title)
    owner = bool(OWNER.search(title))
    group = None
    for part in parts:
        group = match(part)
        if group is None and OWNER.search(part):
            role, employer = split_role(part)
            group = next((g for g, where, rx in RULES if rx.search(employer)), None) if employer else None
            group = group or "BIZ"                      # owns a business whose field isn't clear
        if group:
            break
    status = "auto" if group else "review"
    in_sports = group in ("PRO", "COA", "SPB") or bool(SPORTS_WORDS.search(title))
    return group, status, owner, in_sports


def evaluate(rows):
    """rows: dicts with 'job' and the reviewer's 'group'. Measures the rules against the reviewer."""
    total = len(rows)
    auto = [r for r in rows if classify(r["job"])[1] == "auto"]
    correct = [r for r in auto if classify(r["job"])[0] == r["group"]]
    misses = Counter((r["group"], classify(r["job"])[0]) for r in auto if classify(r["job"])[0] != r["group"])
    return {
        "titles": total,
        "auto_labeled": len(auto),
        "auto_share": len(auto) / total if total else 0,
        "auto_correct": len(correct),
        "auto_accuracy": len(correct) / len(auto) if auto else 0,
        "sent_to_review": total - len(auto),
        "misses": misses,
    }
