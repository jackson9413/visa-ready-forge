"""Brief parsing for visa-ready-forge.

The brief is a plain text file with bracketed sections. Parsing is forgiving:
unknown keys are kept, pipe tables may or may not carry a header row, and
dates may be written in several common formats.

    [Trip]
    Title: Japan and Singapore
    Departure: 2026-03-10
    Return: 2026-03-24

    [Passports]
    Name | Nationality | Passport No | Issued | Expires | DOB
    Alex Morgan | US | 123456789 | 2021-06-02 | 2031-06-01 | 1990-04-12

    [Destinations]
    Country | Arrive | Depart
    Japan | 2026-03-11 | 2026-03-20

    [Transit]
    USA | 2026-03-10 | 2026-03-11

    [Documents]
    Insurance: yes | 30000 EUR | 2026-03-01 to 2026-03-30
"""

import re
from datetime import date, datetime

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

DATE_PATTERNS = [
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), "ymd"),
    (re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$"), "mdy"),
    (re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{1,2})\s+([a-zA-Z]+)\s+(\d{4})$"), "dmonY"),
    (re.compile(r"^([a-zA-Z]+)\s+(\d{1,2}),?\s+(\d{4})$"), "monDY"),
    (re.compile(r"^([a-zA-Z]+)\s+(\d{4})$"), "monY"),
]

SECTION_ALIASES = {
    "trip": "trip", "traveller": "traveller", "travellers": "traveller",
    "traveler": "traveller", "travelers": "traveller",
    "passport": "passports", "passports": "passports",
    "destination": "destinations", "destinations": "destinations",
    "transit": "transit", "history": "history", "documents": "documents",
    "docs": "documents", "notes": "notes", "extra": "notes",
}

KNOWN_SECTION = set(SECTION_ALIASES.values())

PASSPORT_HEADERS = ["name", "nationality", "passport no", "issued", "expires",
                    "dob", "blank pages", "condition"]
COUNTRY_HEADERS = ["country", "arrive", "depart"]


def parse_date(value):
    """Return a date for a string, or None when it cannot be read."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for pattern, kind in DATE_PATTERNS:
        m = pattern.match(text.lower())
        if not m:
            continue
        try:
            if kind == "ymd":
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if kind == "mdy":
                return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
            if kind == "dmy":
                return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            if kind == "dmonY":
                mon = MONTHS.get(m.group(2)[:3])
                if not mon:
                    return None
                return date(int(m.group(3)), mon, int(m.group(1)))
            if kind == "monDY":
                mon = MONTHS.get(m.group(1)[:3])
                if not mon:
                    return None
                return date(int(m.group(3)), mon, int(m.group(2)))
            if kind == "monY":
                mon = MONTHS.get(m.group(1)[:3])
                if not mon:
                    return None
                return date(int(m.group(2)), mon, 1)
        except ValueError:
            return None
    return None


def _norm_key(text):
    return re.sub(r"\s+", " ", str(text).strip().lower())


def split_cells(line):
    parts = [p.strip() for p in str(line).split("|")]
    while parts and parts[-1] == "":
        parts.pop()
    return parts


def _is_header(cells, known):
    if len(cells) < 2:
        return False
    lowered = [_norm_key(c) for c in cells]
    hits = sum(1 for c in lowered if c in known)
    return hits >= 2 and hits >= len(cells) * 0.5


def _row_to_dict(cells, headers):
    row = {}
    for i, cell in enumerate(cells):
        key = headers[i] if i < len(headers) else "field_%d" % (i + 1)
        row[key] = cell
    return row


def _normalise_headers(cells):
    out = []
    for cell in cells:
        key = _norm_key(cell)
        key = key.replace("no.", "no").replace("number", "no")
        out.append(key)
    return out


def parse_brief(text):
    """Parse a brief into a dict of sections.

    Returns {"trip": {...}, "passports": [...], "destinations": [...],
    "transit": [...], "history": [...], "documents": {...},
    "document_list": [...], "notes": [...], "unknown_sections": [...],
    "warnings": [...]}
    """
    result = {
        "trip": {},
        "passports": [],
        "destinations": [],
        "transit": [],
        "history": [],
        "documents": {},
        "document_list": [],
        "notes": [],
        "unknown_sections": [],
        "warnings": [],
        "raw": text or "",
    }
    if not text:
        result["warnings"].append("The brief is empty.")
        return result

    sections = {}
    current = "_root"
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        m = re.match(r"^\[\s*([A-Za-z][A-Za-z _-]*)\s*\]$", stripped)
        if m:
            label = _norm_key(m.group(1))
            current = SECTION_ALIASES.get(label, label)
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)

    for name in sections:
        if name != "_root" and name not in KNOWN_SECTION:
            result["unknown_sections"].append(name)

    def key_values(lines):
        out = {}
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if ":" in stripped:
                key, _, value = stripped.partition(":")
                out.setdefault(_norm_key(key), value.strip())
        return out

    root_kv = key_values(sections.get("_root", []))
    trip = dict(root_kv)
    trip.update(key_values(sections.get("trip", [])))
    result["trip"] = trip

    def parse_table(name, known_headers, target):
        lines = [l for l in sections.get(name, [])
                 if l.strip() and not l.strip().startswith("#")]
        rows = []
        headers = None
        for line in lines:
            cells = split_cells(line)
            if headers is None and _is_header(cells, known_headers):
                headers = _normalise_headers(cells)
                continue
            if headers is None:
                headers = list(known_headers)[:len(cells)]
                headers = _normalise_headers(headers)
            rows.append(_row_to_dict(cells, headers))
        result[target] = rows

    parse_table("passports", PASSPORT_HEADERS, "passports")
    parse_table("destinations", COUNTRY_HEADERS, "destinations")
    parse_table("transit", COUNTRY_HEADERS, "transit")
    parse_table("history", COUNTRY_HEADERS, "history")

    doc_lines = []
    for line in sections.get("documents", []):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        doc_lines.append(stripped)

    docs = {}
    doc_list = []
    for line in doc_lines:
        if ":" in line:
            key, _, value = line.partition(":")
            key = _norm_key(key)
            parts = split_cells(value)
            docs[key] = parts[0] if parts else ""
            doc_list.append({"key": key, "cells": parts, "raw": line})
        else:
            doc_list.append({"key": "", "cells": split_cells(line), "raw": line})
    result["documents"] = docs
    result["document_list"] = doc_list

    notes = []
    for line in sections.get("notes", []) + sections.get("extra", []):
        if line.strip():
            notes.append(line.strip())
    result["notes"] = notes
    return result


def normalise_travellers(parsed):
    """Turn parsed passport rows into traveller dicts."""
    out = []
    for row in parsed.get("passports", []):
        traveller = {
            "name": row.get("name", ""),
            "nationality": row.get("nationality", ""),
            "passport_no": row.get("passport no", "") or row.get("passport", ""),
            "issued": parse_date(row.get("issued")),
            "expires": parse_date(row.get("expires")),
            "dob": parse_date(row.get("dob")),
            "blank_pages": row.get("blank pages", ""),
            "condition": row.get("condition", ""),
        }
        out.append(traveller)
    return out


def parse_flag(text):
    """True / yes / y / confirmed -> True, anything else -> False."""
    if text is None:
        return False
    return _norm_key(text) in {"yes", "y", "true", "1", "done", "confirmed",
                                "obtained", "have", "booked", "have it"}


def parse_amount(text):
    """Pull a number out of a free text amount such as '30000 EUR'."""
    if text is None:
        return None
    if parse_date(text) is not None:
        return None
    m = re.search(r"([0-9][0-9,._]*)", str(text))
    if not m:
        return None
    raw = m.group(1).replace(",", "").replace("_", "")
    try:
        return float(raw)
    except ValueError:
        return None


def detect_currency(text):
    """Return an uppercase currency code found in the text."""
    if not text:
        return None
    m = re.search(r"(?:\b)(USD|EUR|GBP|CAD|AUD|JPY|THB|SGD|CHF|INR|MXN|BRL|ZAR|NZD|KRW|CNY|HKD|AED|SAR)(?:\b)",
                  str(text).upper())
    return m.group(1) if m else None


def today():
    return datetime.now().date()
