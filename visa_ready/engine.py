"""The visa-ready-forge engine.

analyse(brief_text) -> dict

Turns a trip brief into:
  - a 0-100 readiness score across five axes with structural caps
  - findings, each with the evidence, why it matters and a concrete fix
  - a per-traveller, per-country visa and transit requirement table
  - a dated deadline list (visa applications, arrival cards)
  - a document checklist assembled from the actual visa requirement
"""

from datetime import date, timedelta

from .data import (
    COUNTRIES, CORE_DOCUMENTS, NATIONALITIES, REQUIRED_DOCUMENTS,
    REQUIREMENT_LABELS,
)
from .parser import (
    normalise_travellers, parse_amount, parse_brief, parse_date, parse_flag,
    _norm_key,
)
from .rules import (
    AXES, AXIS_LABELS, SEVERITY_WEIGHT, add_months, days_between,
    normalise_nationality, requirement_for, resolve_country, all_rules,
)

# Structural caps: a single failure drags the whole review down no matter
# how good the rest of the file is.
STRUCTURAL_CAPS = {
    "passport_expired_before_departure": (20, 40),
    "passport_expires_during_trip": (20, 40),
    "passport_validity_insufficient": (25, 45),
    "visa_required_not_held": (25, 45),
    "transit_visa_required": (25, 45),
    "visa_window_closed": (30, 45),
    "entry_restricted": (10, 30),
    "yellow_fever_missing": (30, 50),
    "one_way_no_visa": (30, 50),
    "no_departure_date": (30, 40),
    "no_travellers": (25, 40),
    "insurance_cover_too_low": (40, 55),
    "requirement_unknown": (55, 70),
    "arrival_card_window_passed": (55, 70),
    "stay_exceeds_allowance": (25, 45),
    "yellow_fever_too_soon": (45, 60),
}

# Profiles re-weight the axes for a different kind of trip.
PROFILES = {
    "general": {"passport_validity": 25, "visa_eligibility": 25,
                "timing_processing": 20, "documents_money": 15,
                "entry_health": 15},
    "family_with_children": {"passport_validity": 30, "visa_eligibility": 20,
                             "timing_processing": 20, "documents_money": 15,
                             "entry_health": 15},
    "business_travel": {"passport_validity": 20, "visa_eligibility": 25,
                        "timing_processing": 25, "documents_money": 20,
                        "entry_health": 10},
    "transit_only": {"passport_validity": 25, "visa_eligibility": 40,
                     "timing_processing": 20, "documents_money": 5,
                     "entry_health": 10},
    "adventure_remote": {"passport_validity": 25, "visa_eligibility": 25,
                         "timing_processing": 15, "documents_money": 15,
                         "entry_health": 20},
    "first_time_traveller": {"passport_validity": 25, "visa_eligibility": 20,
                             "timing_processing": 15, "documents_money": 25,
                             "entry_health": 15},
}

PROFILE_LABELS = {
    "general": "General trip",
    "family_with_children": "Family with children",
    "business_travel": "Business travel",
    "transit_only": "Transit heavy routing",
    "adventure_remote": "Remote or expedition travel",
    "first_time_traveller": "First time travelling this route",
}

VERDICT_BANDS = [
    (90, "ready_to_travel", "Ready to travel",
     "The file holds together. Apply, file the forms, and keep the copies."),
    (75, "almost_there", "Almost there",
     "A couple of gaps stand between this brief and a smooth departure."),
    (60, "needs_attention", "Needs attention",
     "There are real gaps. Fix the high severity items before you book."),
    (40, "at_risk", "At risk",
     "Something here will probably stop the traveller at the border."),
    (0, "do_not_travel", "Do not travel on this file",
     "This trip is not ready. Resolve the critical items first."),
]

CHECKLIST_SECTIONS = [
    ("passport", "Passport and identity"),
    ("visa", "Visa and entry authorisation"),
    ("money", "Money, insurance and accommodation"),
    ("supporting", "Supporting documents"),
    ("arrival", "At the border"),
]


def _clamp(value, low=0, high=100):
    return max(low, min(high, value))


def _band(score):
    for threshold, key, label, advice in VERDICT_BANDS:
        if score >= threshold:
            return key, label, advice
    return VERDICT_BANDS[-1][1:]


def _axis_scores(findings):
    scores = {}
    for axis in AXES:
        penalty = 0
        for f in findings:
            if f["axis"] != axis:
                continue
            penalty += SEVERITY_WEIGHT.get(f["severity"], 0)
        scores[axis] = _clamp(100 - penalty)
    return scores


def _apply_caps(scores, findings, weights):
    caps_applied = []
    for f in findings:
        cap = STRUCTURAL_CAPS.get(f["id"])
        if not cap:
            continue
        axis_cap, overall_cap = cap
        if scores.get(f["axis"], 100) > axis_cap:
            scores[f["axis"]] = axis_cap
        caps_applied.append({
            "finding_id": f["id"],
            "axis_cap": axis_cap,
            "overall_cap": overall_cap,
            "why": f["title"],
        })
    total_weight = sum(weights[a] for a in AXES)
    overall = int(round(sum(scores[a] * weights[a] / total_weight
                            for a in AXES)))
    for cap in caps_applied:
        if overall > cap["overall_cap"]:
            overall = cap["overall_cap"]
    return scores, overall, caps_applied


def build_context(brief_text, today=None):
    parsed = parse_brief(brief_text)
    trip = parsed["trip"]

    departure = parse_date(trip.get("departure") or trip.get("depart")
                           or trip.get("outbound") or trip.get("out"))
    ret = parse_date(trip.get("return") or trip.get("return date")
                     or trip.get("back") or trip.get("home"))
    if ret is None and departure:
        ret = None

    travellers = normalise_travellers(parsed)
    for t in travellers:
        t["visa_held"] = False
        t["authorisation_held"] = False

    def build_stops(rows, kind):
        stops = []
        for row in rows:
            raw = row.get("country") or row.get("destination") or ""
            code = resolve_country(raw)
            arrive = parse_date(row.get("arrive") or row.get("arrival"))
            depart = parse_date(row.get("depart") or row.get("departure")
                                or row.get("leave"))
            stops.append({
                "code": code,
                "raw": raw,
                "name": COUNTRIES.get(code, {}).get("name", raw) if code else raw,
                "arrive": arrive,
                "depart": depart,
                "purpose": _norm_key(row.get("purpose") or ""),
                "kind": kind,
            })
        return stops

    destinations = build_stops(parsed["destinations"], "destination")
    transit = build_stops(parsed["transit"], "transit")
    history = build_stops(parsed["history"], "history")

    purposes = {}
    for stop in destinations:
        if stop["purpose"]:
            purposes[stop["code"]] = stop["purpose"]

    document_cells = {}
    for entry in parsed["document_list"]:
        if entry["key"]:
            document_cells[entry["key"]] = entry["cells"]

    docs = parsed["documents"]

    # Visa and authorisation flags from the document list.
    for entry in parsed["document_list"]:
        key = entry["key"]
        cells = entry["cells"]
        if not key or not cells:
            continue
        value = cells[0].strip().lower()
        if key in ("visa", "visa held", "visa approved", "visa number",
                   "visa status"):
            for t in travellers:
                t["visa_held"] = parse_flag(value) or value in (
                    "approved", "issued", "held", "granted", "stamped")
        if key in ("eta", "esta", "authorisation", "authorization",
                   "travel authorisation", "travel authorization", "k-eta",
                   "evus", "e-ta"):
            for t in travellers:
                t["authorisation_held"] = parse_flag(value) or value in (
                    "approved", "issued", "granted", "held", "confirmed")

    ctx = {
        "raw": brief_text,
        "parsed": parsed,
        "trip": trip,
        "travellers": travellers,
        "destinations": destinations,
        "transit": transit,
        "history": history,
        "purposes": purposes,
        "documents": docs,
        "document_cells": document_cells,
        "departure": departure,
        "return_date": ret,
        "today": today or date.today(),
        "findings": [],
        "requirements": [],
        "deadlines": [],
        "notes": parsed["notes"],
    }
    return ctx


def build_checklist(ctx):
    """Assemble the document checklist from the actual requirements."""
    seen = set()
    sections = {}

    def put(bucket, text, reason):
        key = (bucket, text.lower())
        if key in seen:
            return
        seen.add(key)
        sections.setdefault(bucket, []).append({
            "item": text,
            "reason": reason,
            "done": False,
        })

    docs = ctx["documents"]
    for item in CORE_DOCUMENTS:
        put("passport", item, "Every trip needs this in hand.")

    reqs = ctx["requirements"]
    strongest = None
    order = {"visa_required": 3, "evisa": 2, "eta": 1, "voa": 1,
             "visa_free": 0, "check": 0, "restricted": 0}
    for r in reqs:
        if order.get(r["requirement"], 0) > order.get(
                strongest["requirement"] if strongest else "", 0):
            strongest = r

    if strongest:
        req = strongest["requirement"]
        country = COUNTRIES.get(strongest["country_code"], {})
        name = country.get("name", strongest["country_code"])
        label = REQUIREMENT_LABELS.get(req, req)
        if req in ("visa_required", "evisa"):
            put("visa", "Apply for the %s visa (%s)" % (name, label),
                "Your passport needs a %s for %s." % (label, name))
            put("visa", "Print the visa approval and carry it",
                "A screenshot on a phone can fail at a gate with no signal.")
            for doc in REQUIRED_DOCUMENTS.get(req, []):
                put("supporting", doc,
                    "Standard for a %s application to %s." % (label, name))
        elif req == "eta":
            card = country.get("arrival_card") or {}
            put("visa", "Approved %s" % (card.get("name") or name + " authorisation"),
                "Boarding is checked against it.")
            for doc in REQUIRED_DOCUMENTS.get("eta", []):
                put("visa", doc, "Expected with the authorisation.")
        elif req == "voa":
            put("visa", "Visa fee for the %s visa on arrival" % name,
                "Paid at the border.")
            for doc in REQUIRED_DOCUMENTS.get("voa", []):
                put("visa", doc, "Asked for at the border.")
        elif req == "visa_free":
            put("visa", "No visa needed for %s - keep the proof anyway" % name,
                "Shows you checked rather than assumed.")
            for doc in REQUIRED_DOCUMENTS.get("visa_free", []):
                put("arrival", doc, "Expected at the border.")

    # Insurance and money.
    if docs.get("insurance") or any(
            COUNTRIES.get(r["country_code"], {}).get("insurance_required")
            for r in reqs):
        put("money", "Travel insurance certificate (original and copy)",
            "Entry and visa files both want it.")
        put("money", "Insurance card number and the 24 hour assistance line "
                     "written on paper",
            "Phones die, luggage gets locked in the hold.")
    put("money", "Credit card and a backup card in different places",
        "One card lost in transit should not end the trip.")
    for dest in ctx["destinations"]:
        country = COUNTRIES.get(dest["code"])
        if country and country.get("funds"):
            currency, amount = country["funds"]
            put("money", "Proof of funds: about %s %s" % (currency, amount),
                "%s may ask for it at the border." % country["name"])

    # Arrival day.
    for dest in ctx["destinations"]:
        country = COUNTRIES.get(dest["code"])
        if not country:
            continue
        if country.get("arrival_card"):
            card = country["arrival_card"]
            put("arrival", "File the %s before departure" % card["name"],
                "Cannot be filed after the window opens on the day.")
        if country.get("yellow_fever"):
            put("arrival", "Original yellow fever certificate, if the route "
                           "touches an endemic country",
                "Only the original certificate is accepted.")
        put("arrival", "Addresses and contact numbers written down on paper",
            "Maps and contacts fail without a connection.")

    ordered = []
    for key, label in CHECKLIST_SECTIONS:
        if key in sections:
            ordered.append({"key": key, "label": label,
                            "items": sections[key]})
    return ordered


def _serialise(rows, date_fields):
    """Copy rows and turn date objects into ISO strings for JSON."""
    out = []
    for row in rows:
        item = dict(row)
        for field in date_fields:
            value = item.get(field)
            if hasattr(value, "isoformat"):
                item[field] = value.isoformat()
        out.append(item)
    return out


def analyse(brief_text, today=None, profile="general"):
    ctx = build_context(brief_text, today=today)

    all_rules(ctx)

    findings = ctx["findings"]
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1

    axis_scores = _axis_scores(findings)

    weights = PROFILES.get(profile, PROFILES["general"])
    axis_scores, overall, caps_applied = _apply_caps(axis_scores, findings,
                                                       weights)

    key, label, advice = _band(overall)

    # Fix plan: each fix states the points it buys back.
    fix_plan = []
    seen_fix = set()
    for f in sorted(findings,
                    key=lambda x: (-SEVERITY_WEIGHT.get(x["severity"], 0),
                                   x["axis"], x["id"])):
        if f["severity"] == "info":
            continue
        if f["fix"] in seen_fix:
            continue
        seen_fix.add(f["fix"])
        gain = SEVERITY_WEIGHT.get(f["severity"], 0)
        fix_plan.append({
            "id": f["id"],
            "action": f["fix"],
            "severity": f["severity"],
            "axis": f["axis"],
            "axis_label": AXIS_LABELS.get(f["axis"], f["axis"]),
            "evidence": f["evidence"],
            "estimated_points": gain,
        })

    requirements = []
    for r in ctx["requirements"]:
        country = COUNTRIES.get(r["country_code"], {})
        item = dict(r)
        item["country_name"] = r.get("country_name") or country.get("name", "")
        item["validity_months"] = country.get("validity_months")
        item["stay_allowed_days"] = country.get("stay_days")
        item["processing_range"] = r.get("processing_range")
        requirements.append(item)

    deadlines = sorted(ctx["deadlines"], key=lambda d: (d["date"], d["label"]))

    return {
        "score": overall,
        "verdict": key,
        "verdict_label": label,
        "verdict_advice": advice,
        "profile": profile,
        "profile_label": PROFILE_LABELS.get(profile, profile),
        "axis_scores": axis_scores,
        "axis_labels": AXIS_LABELS,
        "axis_weights": weights,
        "counts": counts,
        "findings": findings,
        "caps_applied": caps_applied,
        "fix_plan": fix_plan,
        "requirements": requirements,
        "deadlines": deadlines,
        "checklist": build_checklist(ctx),
        "travellers": _serialise(ctx["travellers"], ("issued", "expires",
                                                      "dob")),
        "destinations": _serialise(ctx["destinations"], ("arrive", "depart")),
        "transit": _serialise(ctx["transit"], ("arrive", "depart")),
        "trip": ctx["trip"],
        "departure": ctx["departure"].isoformat() if ctx["departure"] else None,
        "return_date": (ctx["return_date"].isoformat()
                        if ctx["return_date"] else None),
        "notes": ctx["notes"],
        "warnings": ctx["parsed"]["warnings"],
        "unknown_sections": ctx["parsed"]["unknown_sections"],
        "documents": ctx["documents"],
        "generated_at": date.today().isoformat(),
    }
