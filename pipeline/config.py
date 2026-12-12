"""Shared settings: sports, paths and the school's email domain."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT, "data", "all_sports")
RAW_DIR = os.path.join(DATA_DIR, "raw")
OUTPUT_DIR = os.path.join(ROOT, "outputs")
DOCS_DIR = os.path.join(ROOT, "docs")

# sheet code -> sport name, in the order the sheets appear in the workbook
SPORTS = {
    "MSOC": "Men's soccer", "WSOC": "Women's soccer", "MXC": "Men's cross country", "WXC": "Women's cross country",
    "VB": "Volleyball", "MBB": "Men's basketball", "WBB": "Women's basketball", "SWIM": "Swimming & diving",
    "BASE": "Baseball", "SOFT": "Softball", "BVB": "Beach volleyball", "MGOLF": "Men's golf",
    "WGOLF": "Women's golf", "MTEN": "Men's tennis", "WTEN": "Women's tennis",
}
ALL = "All sports"
MENS_SHEETS = {"MSOC", "MXC", "MBB", "BASE", "MGOLF", "MTEN"}   # an athlete can only be on sheets of one side

# A school address does not count as a way to reach a graduate (in the real file this was fgcu.edu)
SCHOOL_EMAIL_DOMAIN = "eagle.example.edu"

# Placeholders typed into the sheets that mean "we looked and found nothing"
PLACEHOLDERS = {"?", "n/a", "na", "none", "-", "not on roster"}
UIN_NOT_FOUND = {"NO MATCH", "CHECK MANUALLY"}
