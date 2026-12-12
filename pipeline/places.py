"""Step 6: turn free-text locations into an area, a U.S. state and a country.

"Ft Myers", "Fort Myers, Florida" and "SWFL" are all Southwest Florida;
"NYC" and "Brooklyn, NY" are both New York. When a profile lists two places
("Vermont/SWFL") the first one counts. A location nothing here understands
returns None and shows up in the data quality report.
"""
SOUTHWEST_FLORIDA = {"fort myers", "ft myers", "naples", "cape coral", "estero", "bonita springs", "swfl", "punta gorda",
                     "lehigh acres", "port charlotte", "sanibel", "marco island"}
OTHER_FLORIDA = {"tampa", "st. petersburg", "st petersburg", "sarasota", "clearwater", "bradenton", "orlando", "winter park",
                 "oviedo", "miami", "fort lauderdale", "ft lauderdale", "boca raton", "west palm beach", "jacksonville",
                 "st augustine", "gainesville", "pensacola", "tallahassee", "daytona beach", "lakeland", "florida"}
STATES = {"AL": "Alabama", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado", "CT": "Connecticut",
          "DE": "Delaware", "GA": "Georgia", "HI": "Hawaii", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "MA": "Massachusetts", "MD": "Maryland", "MI": "Michigan", "MN": "Minnesota",
          "MO": "Missouri", "NC": "North Carolina", "NJ": "New Jersey", "NM": "New Mexico", "NV": "Nevada", "NY": "New York",
          "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "SC": "South Carolina", "TN": "Tennessee",
          "TX": "Texas", "UT": "Utah", "VA": "Virginia", "WA": "Washington", "WI": "Wisconsin", "DC": "Washington, D.C."}
US_CITIES = {"charlotte": "North Carolina", "raleigh": "North Carolina", "durham": "North Carolina", "austin": "Texas",
             "dallas": "Texas", "houston": "Texas", "los angeles": "California", "san diego": "California",
             "san francisco": "California", "atlanta": "Georgia", "savannah": "Georgia", "nashville": "Tennessee",
             "knoxville": "Tennessee", "new york": "New York", "nyc": "New York", "brooklyn": "New York",
             "chicago": "Illinois", "minneapolis": "Minnesota", "st paul": "Minnesota", "columbus": "Ohio",
             "cincinnati": "Ohio", "pittsburgh": "Pennsylvania", "philadelphia": "Pennsylvania", "indianapolis": "Indiana",
             "st louis": "Missouri", "denver": "Colorado", "phoenix": "Arizona", "boston": "Massachusetts",
             "arlington": "Virginia", "charleston": "South Carolina", "detroit": "Michigan", "seattle": "Washington",
             "louisville": "Kentucky"}
COUNTRIES = {"canada", "germany", "australia", "france", "denmark", "united kingdom", "brazil", "sweden", "spain",
             "netherlands", "switzerland", "mexico", "italy", "japan", "colombia", "greece", "latvia", "ireland"}
COUNTRY_ALIASES = {"england": "United Kingdom", "scotland": "United Kingdom", "uk": "United Kingdom",
                   "mexico city": "Mexico", "tokyo": "Japan"}
UNKNOWN = {"", "?", "n/a", "unknown"}


def parse_location(raw):
    """-> (area, state, country), or None if empty or not understood.

    area is one of: Southwest Florida, Elsewhere in Florida, Other U.S. states, Outside the U.S.
    """
    if raw is None:
        return None
    text = raw.split("/")[0].strip().rstrip(",")
    if text.lower() in UNKNOWN:
        return None
    parts = [p.strip() for p in text.split(",") if p.strip()]
    lower = [p.lower() for p in parts]
    for p in lower:
        if p in COUNTRIES:
            return ("Outside the U.S.", None, p.title() if p != "united kingdom" else "United Kingdom")
        if p in COUNTRY_ALIASES:
            return ("Outside the U.S.", None, COUNTRY_ALIASES[p])
    city, last = lower[0], lower[-1]
    in_florida = len(parts) == 1 or last in ("fl", "florida")
    if in_florida and city in SOUTHWEST_FLORIDA:
        return ("Southwest Florida", "Florida", "United States")
    if in_florida and city in OTHER_FLORIDA:
        return ("Elsewhere in Florida", "Florida", "United States")
    state = None
    if len(parts) > 1:
        state = STATES.get(parts[-1].upper()) or next((s for s in STATES.values() if s.lower() == last), None)
    state = state or US_CITIES.get(city) or next((s for s in STATES.values() if s.lower() == city), None)
    if state:
        return ("Other U.S. states", state, "United States")
    return None
