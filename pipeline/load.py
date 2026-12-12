"""Step 1: read every sport sheet and stack them into one master table.

Each sheet has its own column order and slightly different header spellings
("Job " with a trailing space, "Phone #", "Grad Year" vs "Grad Yr"). Every
header is mapped to one standard name, so a header we have never seen stops
the run instead of being silently dropped.
"""
import glob
import os
import re

import pandas as pd

from .config import SPORTS

COLUMN_NAMES = {
    "first name": "first_name", "last name": "last_name", "full name": "full_name",
    "year 1": "season_1", "year 2": "season_2", "year 3": "season_3", "year 4": "season_4",
    "no. of letters": "letters", "grad yr": "grad_term", "grad year": "grad_term",
    "degree/major": "major", "major": "major", "uin": "uin", "hometown": "hometown",
    "linkedin": "linkedin", "job": "job", "location": "location",
    "email": "personal_email", "personal email": "personal_email", "school email": "school_email",
    "phone": "phone", "phone #": "phone",
}
SEASON_COLS = ["season_1", "season_2", "season_3", "season_4"]


def standard_name(header):
    key = re.sub(r"\s+", " ", str(header)).strip().lower()
    if key not in COLUMN_NAMES:
        raise KeyError(f"Unknown column header: {header!r}. Add it to COLUMN_NAMES.")
    return COLUMN_NAMES[key]


def clean_cell(value):
    """Trim text; turn empty cells into None."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def load_sheets(raw_dir):
    """Return one row per athlete per sport (a "roster spot"), all sheets stacked."""
    frames = []
    for path in sorted(glob.glob(os.path.join(raw_dir, "*.csv"))):
        code = os.path.splitext(os.path.basename(path))[0]
        if code not in SPORTS:
            raise KeyError(f"Sheet {code} is not in config.SPORTS")
        sheet = pd.read_csv(path, dtype=str, keep_default_na=False)
        sheet.columns = [standard_name(c) for c in sheet.columns]
        sheet.insert(0, "source_row", range(2, len(sheet) + 2))   # row 1 is the header, like in Excel
        sheet.insert(0, "sport", SPORTS[code])
        sheet.insert(0, "sport_code", code)
        frames.append(sheet)
    spots = pd.concat(frames, ignore_index=True)
    for col in spots.columns:
        if col not in ("source_row",):
            spots[col] = spots[col].map(clean_cell)
    spots = spots[spots["full_name"].notna()].copy()             # blank filler rows at the bottom of a sheet
    spots["source_ref"] = spots["sport_code"] + ":" + spots["source_row"].astype(str)
    spots["sport_order"] = spots["sport_code"].map(list(SPORTS).index)
    spots = spots.astype(object)
    return spots.where(spots.notna(), None).reset_index(drop=True)   # empty cells are None, never NaN


def season_years(row):
    """Season labels like "2016" or "2015-16" -> the year each season ended."""
    years = []
    for col in SEASON_COLS:
        label = row.get(col)
        if not label:
            continue
        m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?", label)
        if m:
            years.append(int(m.group(1)) + (1 if m.group(2) else 0))
    return years
