"""Rules for visa-ready-forge.

Every rule appends a finding to the context. A finding carries the evidence
that triggered it, why it matters and a concrete fix.

Axes
-----
passport_validity  : will the passport itself let them travel
visa_eligibility   : do they have the right permission to enter
timing_processing  : will the paperwork arrive in time
documents_money    : will the supporting file be accepted
entry_health       : what the border and the airline will ask for
"""

from datetime import date, timedelta

from .data import (
    COUNTRIES, COUNTRY_ALIASES, NATIONALITIES, POLIO_COUNTRIES,
    SCHENGEN_MEMBERS,
    REQUIRED_DOCUMENTS, CORE_DOCUMENTS, TRANSIT_RULES, YF_ENDEMIC,
    YF_REQUIRED_DESTINATIONS, REQUIREMENT_LABELS,
)
from .parser import (
    detect_currency, parse_amount, parse_flag, parse_date, _norm_key,
)

SEVERITY_WEIGHT = {"critical": 25, "high": 12, "medium": 5, "low": 2, "info": 0}

AXES = ["passport_validity", "visa_eligibility", "timing_processing",
        "documents_money", "entry_health"]

AXIS_LABELS = {
    "passport_validity": "Passport validity",
    "visa_eligibility": "Visa and transit eligibility",
    "timing_processing": "Timing and processing",
    "documents_money": "Documents and money",
    "entry_health": "Entry and health",
}

# Visa-free stay allowances and how they are counted.
ROLLING_WINDOW_DAYS = 180


def add(ctx, fid, severity, axis, title, evidence, why, fix, scope=""):
    ctx["findings"].append({
        "id": fid,
        "severity": severity,
        "axis": axis,
        "title": title,
        "evidence": evidence,
        "why": why,
        "fix": fix,
        "scope": scope,
    })


def add_months(base, months):
    """Add months to a date, clamping the day to the end of the month."""
    if base is None:
        return None
    total = base.month - 1 + months
    year = base.year + total // 12
    month = total % 12 + 1
    day = base.day
    while True:
        try:
            return date(year, month, day)
        except ValueError:
            day -= 1
            if day < 1:
                return None


def resolve_country(name):
    """Map a free text country to a country code, or None."""
    if not name:
        return None
    key = _norm_key(name)
    if not key:
        return None
    if key in COUNTRIES:
        return key
    if key in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[key]
    for code, country in COUNTRIES.items():
        if _norm_key(country["name"]) == key:
            return code
    for code, full in NATIONALITIES.items():
        if _norm_key(full) == key:
            return code
    return None


def normalise_nationality(value):
    """Map a free text nationality to a 2 letter code, or None."""
    if not value:
        return None
    key = _norm_key(value)
    if key.upper() in NATIONALITIES:
        return key.upper()
    for code, full in NATIONALITIES.items():
        if _norm_key(full) == key:
            return code
    aliases = {
        "us": "US", "usa": "US", "american": "US", "united states of america": "US",
        "uk": "GB", "british": "GB", "english": "GB", "britain": "GB",
        "uae": "AE", "emirati": "AE", "korean": "KR", "indian": "IN",
        "chinese": "CN", "japanese": "JP", "canadian": "CA",
        "australian": "AU", "brazilian": "BR", "mexican": "MX",
        "dutch": "NL", "german": "DE", "french": "FR", "spanish": "ES",
        "italian": "IT", "swiss": "CH", "irish": "IE", "nz": "NZ",
        "new zealand": "NZ", "kiwi": "NZ", "singaporean": "SG",
        "turkish": "TR", "turkiye": "TR", "south african": "ZA",
    }
    return aliases.get(key)


def requirement_for(country_code, nationality_code):
    """Return (requirement, source) for a nationality and country."""
    country = COUNTRIES.get(country_code)
    if not country:
        return "check", "unknown_country"
    if not nationality_code:
        return "check", "unknown_nationality"
    if nationality_code in country["visa"]:
        return country["visa"][nationality_code], "explicit"
    return country["default"], "default"


def days_between(a, b):
    if not a or not b:
        return None
    return (b - a).days


# ----------------------------------------------------------------------
# Passport validity
# ----------------------------------------------------------------------

def passport_rules(ctx):
    travellers = ctx["travellers"]
    if not travellers:
        add(ctx, "no_travellers", "critical", "passport_validity",
            "No travellers in the brief",
            "The [Passports] section is empty or missing",
            "Every check in this tool starts from whose passport is travelling. "
            "Without a traveller there is nothing to verify.",
            "Add a [Passports] table with one row per traveller: name, "
            "nationality, passport number, issued date and expiry date.")
        return

    destinations = ctx["destinations"]
    departure = ctx["departure"]
    ret = ctx["return_date"]

    for trav in travellers:
        scope = trav["name"] or "traveller"
        expires = trav["expires"]
        issued = trav["issued"]
        dob = trav["dob"]
        label = scope + " passport"

        if not trav["nationality"]:
            add(ctx, "missing_nationality", "critical", "passport_validity",
                "Passport nationality missing",
                "%s: nationality not given" % scope,
                "The nationality decides the visa requirement for every stop. "
                "Without it the tool cannot tell you what is needed.",
                "Add the nationality column to the [Passports] table.",
                scope)

        if not trav["passport_no"]:
            add(ctx, "missing_passport_number", "medium", "passport_validity",
                "Passport number missing",
                "%s: no passport number" % scope,
                "Most visa applications and online authorisations are keyed to "
                "the passport number. A typo there is the single most common "
                "reason an application is rejected.",
                "Add the passport number exactly as printed, including the "
                "letter prefix.", scope)

        if not expires:
            add(ctx, "missing_expiry", "critical", "passport_validity",
                "Passport expiry date missing",
                "%s: no expiry date" % scope,
                "Most countries require the passport to be valid for some "
                "months beyond the trip. You cannot check that without the "
                "expiry date.",
                "Add the expiry date to the [Passports] table.", scope)
            continue

        if departure and expires < departure:
            add(ctx, "passport_expired_before_departure", "critical",
                "passport_validity",
                "Passport expires before departure",
                "%s expires %s, departure %s" % (scope, expires, departure),
                "The airline will refuse to board, and the border will refuse "
                "to admit. There is no workaround on the day.",
                "Renew the passport. Budget weeks: emergency services exist in "
                "most countries but issue a limited-validity travel document.",
                scope)
            continue

        if ret and expires < ret:
            add(ctx, "passport_expires_during_trip", "critical",
                "passport_validity",
                "Passport expires during the trip",
                "%s expires %s, return %s" % (scope, expires, ret),
                "The second half of the trip would be travelled on an expired "
                "passport.",
                "Renew before you book, or shorten the trip to fit inside the "
                "validity window.", scope)

        if issued and departure and issued > departure:
            add(ctx, "passport_not_yet_issued", "high", "passport_validity",
                "Passport issue date is after the departure date",
                "%s issued %s, departure %s" % (scope, issued, departure),
                "A passport that does not exist yet on the travel date cannot "
                "be used, and any visa applied for with it will be invalid.",
                "Correct the issue date, or apply for the visa only once the "
                "new passport is in hand.", scope)

        if issued and expires and issued > expires:
            add(ctx, "passport_dates_inverted", "critical", "passport_validity",
                "Passport issue date is after the expiry date",
                "%s issued %s expires %s" % (scope, issued, expires),
                "The dates are impossible, so one of them is wrong and every "
                "downstream check is unreliable.",
                "Check the dates against the physical passport and re-run.",
                scope)

        # Required validity months: the strictest stop on the trip governs.
        strictest = None
        for dest in destinations:
            country = COUNTRIES.get(dest["code"])
            if not country:
                continue
            months = country["validity_months"]
            if not months:
                continue
            anchor = dest.get("depart") or departure or ret
            if not anchor:
                continue
            needed_until = add_months(anchor, months)
            if not needed_until:
                continue
            if strictest is None or needed_until > strictest["needed_until"]:
                strictest = {"needed_until": needed_until,
                             "country": country,
                             "anchor": anchor,
                             "months": months}
        if strictest and expires < strictest["needed_until"]:
            months = strictest["months"]
            country = strictest["country"]
            needed_until = strictest["needed_until"]
            gap = days_between(expires, strictest["anchor"]) or 0
            add(ctx, "passport_validity_insufficient", "critical",
                "passport_validity",
                "Passport valid for less than %d months after %s"
                % (months, country["name"]),
                "%s expires %s, %s requires validity until about %s"
                % (scope, expires, country["name"], needed_until),
                "%s expects the passport to stay valid for %d months past the "
                "date you leave. Yours runs out %d days before that point, so "
                "entry is refused even though the passport has not expired."
                % (country["name"], months, -gap),
                "Renew the passport before %s, or move the trip earlier."
                % needed_until, scope)

        # Schengen: passport must have been issued within the last 10 years.
        for dest in destinations:
            if dest["code"] not in SCHENGEN_MEMBERS:
                continue
            if issued and departure:
                age_years = (departure - issued).days / 365.25
                if age_years > 10:
                    add(ctx, "passport_issued_over_10_years", "high",
                        "passport_validity",
                        "Passport issued more than 10 years ago",
                        "%s issued %s, travel %s" % (scope, issued, departure),
                        "Schengen requires the passport itself to have been "
                        "issued within the last 10 years, even when it has not "
                        "expired. A passport renewed with an old booklet in "
                        "your hand is fine; the issue date on the document is "
                        "what counts.",
                        "Check the issue date printed on the passport bio "
                        "page. If it is over 10 years old, renew.", scope)

        # Blank pages: two are needed for a visa sticker in most countries.
        blank = trav.get("blank_pages")
        if blank:
            try:
                count = int(str(blank).strip())
            except ValueError:
                count = None
            if count is not None and count < 2:
                add(ctx, "insufficient_blank_pages", "high", "passport_validity",
                    "Fewer than two blank pages in the passport",
                    "%s: %s blank pages" % (scope, count),
                    "A visa sticker or entry stamp needs a full page, and two "
                    "blank pages is the standard ask at consulates. Border "
                    "officers can refuse entry on a full passport.",
                    "Apply for a new passport now. Inserting loose pages at a "
                    "consulate is a gamble on how that particular post treats "
                    "it.", scope)

        # Damaged passport.
        condition = _norm_key(trav.get("condition") or "")
        if condition and condition not in {"good", "ok", "fine", "clean",
                                            "new", "excellent"}:
            add(ctx, "passport_damaged", "high", "passport_validity",
                "Passport reported as damaged",
                "%s: condition %s" % (scope, trav.get("condition")),
                "A passport with a torn data page, water damage, a broken "
                "binding or a peeling laminate can be refused as invalid, and "
                "a visa already in it will be treated the same way.",
                "Photograph the damage, then ask the issuing authority "
                "whether the document is still considered valid before you "
                "travel.", scope)

        # Child passports.
        if dob and departure:
            age = (departure - dob).days / 365.25
            if age < 18:
                add(ctx, "child_traveller", "medium", "passport_validity",
                    "Traveller is a minor",
                    "%s is %d on %s" % (scope, int(age), departure),
                    "Child passports are usually issued for five years only, "
                    "so validity runs out far sooner than an adult passport. "
                    "Some destinations also need a parental consent letter "
                    "and, when only one parent travels, a notarised "
                    "permission from the other.",
                    "Confirm the passport will still be valid past the trip "
                    "plus the destination margin, and prepare a consent "
                    "letter and a copy of the birth certificate.", scope)

        # Expiring soon after the trip.
        if ret and expires and days_between(ret, expires) is not None:
            remaining = days_between(ret, expires)
            if 0 <= remaining <= 90:
                add(ctx, "passport_expiring_soon", "medium", "passport_validity",
                    "Passport expires soon after the trip",
                    "%s expires %s, return %s (%d days of margin)"
                    % (scope, expires, ret, remaining),
                    "Most airlines and many consulates want six months of "
                    "validity left, and some destinations check against the "
                    "date you land back rather than the date you leave.",
                    "Renew now if the trip is not urgent. A passport that "
                    "expires within six months of your return can still "
                    "trigger a secondary check at the border.", scope)


# ----------------------------------------------------------------------
# Visa and transit eligibility
# ----------------------------------------------------------------------

def visa_rules(ctx):
    travellers = ctx["travellers"]
    destinations = ctx["destinations"]
    transit = ctx["transit"]
    purposes = ctx["purposes"]

    seen_pairs = set()

    for dest in destinations:
        code = dest["code"]
        country = COUNTRIES.get(code)
        if not country:
            add(ctx, "destination_unknown", "high", "visa_eligibility",
                "Destination not in the built-in data",
                "Destination %s is not covered" % (dest.get("raw") or code),
                "Without the country rules the tool cannot check the visa, the "
                "passport validity margin or the arrival paperwork for this "
                "stop.",
                "Check the official embassy site for %s and add the result to "
                "the brief notes." % (dest.get("raw") or "this destination"),
                code)
            continue

        groups = {}
        for trav in travellers:
            nat = normalise_nationality(trav.get("nationality"))
            groups.setdefault(nat, []).append(trav)

        for nat, group in groups.items():
            req, source = requirement_for(code, nat)
            key = (nat, code)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            scope = ", ".join(t.get("name") or "traveller" for t in group)

            for trav in group:
                ctx["requirements"].append({
                    "traveller": trav.get("name") or "Traveller",
                    "nationality": nat or trav.get("nationality") or "",
                    "country_code": code,
                    "country_name": country["name"],
                    "requirement": req,
                    "requirement_label": REQUIREMENT_LABELS.get(req, req),
                    "source": source,
                    "kind": "destination",
                    "stay_days": days_between(dest.get("arrive"),
                                              dest.get("depart")),
                })

            held = all(t.get("visa_held") for t in group)
            authorised = all(t.get("authorisation_held") for t in group)

            if req == "check":
                add(ctx, "requirement_unknown", "high", "visa_eligibility",
                    "Visa requirement unknown for this passport",
                    "%s with %s passport entering %s"
                    % (scope, nat or "unknown", country["name"]),
                    "The built-in data does not decide this combination, and "
                    "guessing is how people get stopped at the border.",
                    "Check the official %s immigration page for a %s passport "
                    "and record the answer in the notes."
                    % (country["name"], NATIONALITIES.get(nat, nat or "your")),
                    scope)
                continue

            if req == "restricted":
                add(ctx, "entry_restricted", "critical", "visa_eligibility",
                    "Entry is not permitted on this passport",
                    "%s passport for %s" % (nat, country["name"]),
                    "This passport cannot enter without a special permit, and "
                    "a standard tourist visa will not change that.",
                    "Look into the specific permit route for your passport, "
                    "or change the destination.", scope)
                continue

            if req == "visa_required":
                if not held:
                    add(ctx, "visa_required_not_held", "critical",
                        "visa_eligibility",
                        "A consular visa is required and none is held",
                        "%s passport travelling to %s"
                        % (scope, country["name"]),
                        "%s needs a visa in advance for this passport. "
                        "Without it the airline will refuse boarding on a "
                        "one-way ticket." % country["name"],
                        "Apply for the visa now. Work back from the departure "
                        "date using the processing time in the deadline list.",
                        scope)
            elif req == "evisa":
                if not held:
                    add(ctx, "evisa_required_not_held", "high",
                        "visa_eligibility",
                        "An e-visa is required and none is held",
                        "%s passport travelling to %s"
                        % (scope, country["name"]),
                        "%s issues this visa online, which is fast but not "
                        "instant. The approval has to print with the passport "
                        "details exactly right." % country["name"],
                        "Apply online now and confirm the name and passport "
                        "number on the approval match the passport.",
                        scope)
            elif req == "eta":
                if not authorised:
                    card = country.get("arrival_card") or {}
                    add(ctx, "eta_required_not_held", "high",
                        "visa_eligibility",
                        "A travel authorisation is required and none is held",
                        "%s passport travelling to %s"
                        % (scope, country["name"]),
                        "The %s is a short online form linked to the "
                        "passport. It is not a visa but it is checked before "
                        "boarding." % (card.get("name") or country["name"]),
                        "Apply for it before you book anything non "
                        "refundable, and keep the approval reference number.",
                        scope)
            elif req == "voa":
                add(ctx, "voa_expected_queue", "low", "visa_eligibility",
                    "Visa on arrival means a queue and a fee at the border",
                    "%s passport travelling to %s" % (scope, country["name"]),
                    "This works, but the line is long, the fee is cash or a "
                    "card you may not have, and the officer can still say no.",
                    "Have the funds, the accommodation proof and the onward "
                    "ticket ready, and arrive early in the day.", scope)

            # Stay length against the visa-free allowance.
            allowance = country.get("stay_days")
            stay = days_between(dest.get("arrive"), dest.get("depart"))
            if req in ("visa_free", "voa", "eta") and allowance and stay                     and stay > allowance:
                add(ctx, "stay_exceeds_allowance", "critical",
                    "visa_eligibility",
                    "Stay is longer than the visa-free allowance",
                    "%d days in %s against a %d day allowance"
                    % (stay, country["name"], allowance),
                    "The visa-free window is a hard limit, not a target. "
                    "Staying past it is an overstay, which is a fine, an "
                    "entry ban and a black mark on every future application.",
                    "Cut the stay to the allowance, or get a visa that covers "
                    "the longer trip.", scope)

        # Purpose mismatch.
        purpose = purposes.get(code)
        if purpose and purpose not in ("tourism", "tourist", "leisure",
                                       "visiting", "holiday", "visit"):
            if country["visa"].get(normalise_nationality(
                    travellers[0].get("nationality") if travellers else "")) == "evisa":
                add(ctx, "purpose_may_need_different_visa", "medium",
                    "visa_eligibility",
                    "Purpose may need a different visa type",
                    "Purpose for %s is %s" % (country["name"], purpose),
                    "Tourist e-visas are often valid for tourism only. A "
                    "business, work or study trip needs the matching category, "
                    "which is a different form, a different fee and a longer "
                    "processing time.",
                    "Check which category covers %s and pick the right "
                    "application before you submit." % purpose, code)

    # Transit rules.
    for stop in transit:
        code = stop["code"]
        rules = TRANSIT_RULES.get(code)
        if not rules:
            continue
        country = COUNTRIES.get(code)
        groups = {}
        for trav in travellers:
            nat = normalise_nationality(trav.get("nationality"))
            if nat:
                groups.setdefault(nat, []).append(trav)
        for nat, group in groups.items():
            need = None
            if nat in rules.get("visa_required", []):
                need = "visa_required"
            elif nat in rules.get("eta", []):
                need = "eta"
            elif nat in rules.get("visa_free", []):
                need = "visa_free"
            if need is None:
                continue

            scope = ", ".join(t.get("name") or "traveller" for t in group)
            authorised = all(t.get("authorisation_held") for t in group)

            for trav in group:
                ctx["requirements"].append({
                    "traveller": trav.get("name") or "Traveller",
                    "nationality": nat,
                    "country_code": code,
                    "country_name": (country["name"] if country else code),
                    "requirement": need,
                    "requirement_label": REQUIREMENT_LABELS.get(need, need),
                    "source": "transit_rule",
                    "kind": "transit",
                    "stay_days": days_between(stop.get("arrive"),
                                              stop.get("depart")),
                })

            if need == "visa_required":
                add(ctx, "transit_visa_required", "critical",
                    "visa_eligibility",
                    "Transit through %s needs a visa"
                    % (country["name"] if country else code),
                    "%s transiting %s"
                    % (scope, country["name"] if country else code),
                    rules.get("note", ""),
                    "Apply for the transit visa, or change the routing so the "
                    "travellers do not pass through that country.", scope)
            elif need == "eta":
                if not authorised:
                    add(ctx, "transit_authorisation_required", "high",
                        "visa_eligibility",
                        "Transit through %s needs an approved authorisation"
                        % (country["name"] if country else code),
                        "%s transiting %s"
                        % (scope, country["name"] if country else code),
                        rules.get("note", ""),
                        "Apply for the authorisation before you book the "
                        "connection.", scope)

    # Rolling window for visa-free travellers in the US.
    us_stays = []
    for dest in destinations:
        if dest["code"] == "usa":
            us_stays.append(days_between(dest.get("arrive"), dest.get("depart")) or 0)
    for stop in transit:
        if stop["code"] == "usa":
            us_stays.append(days_between(stop.get("arrive"), stop.get("depart")) or 0)
    if us_stays:
        for trav in travellers:
            nat = normalise_nationality(trav.get("nationality"))
            if nat and nat in TRANSIT_RULES.get("usa", {}).get("visa_free", []):
                total = sum(us_stays)
                if total > ROLLING_WINDOW_DAYS:
                    add(ctx, "rolling_window_exceeded", "high",
                        "visa_eligibility",
                        "Total US days exceed the visa waiver allowance",
                        "%d days in or transiting the US" % total,
                        "The visa waiver allowance is counted over a rolling "
                        "180 days, not per trip. More than %d days inside the "
                        "window needs a visa."
                        % ROLLING_WINDOW_DAYS,
                        "Shorten the US portion or apply for a visa.",
                        trav.get("name") or "traveller")

    # Mixed nationalities.
    nats = sorted(set(n for n in
                      (normalise_nationality(t.get("nationality"))
                       for t in travellers if t.get("nationality")) if n))
    if len(nats) > 1:
        add(ctx, "mixed_nationalities", "medium", "visa_eligibility",
            "The group holds more than one nationality",
            "Nationalities in the group: %s"
            % ", ".join(NATIONALITIES.get(n, n) for n in nats),
            "Each passport carries its own entry rules. A visa for one "
            "traveller does not cover the rest of the group, and the "
            "travellers with the weakest passport often set the pace for "
            "the whole trip.",
            "Work out the requirement for each nationality separately and "
            "start with the longest processing time, not the shortest.",
            "group")


# ----------------------------------------------------------------------
# Timing and processing
# ----------------------------------------------------------------------

def timing_rules(ctx):
    departure = ctx["departure"]
    today = ctx["today"]
    destinations = ctx["destinations"]
    transit = ctx["transit"]

    if not departure:
        add(ctx, "no_departure_date", "critical", "timing_processing",
            "No departure date in the brief",
            "The [Trip] section has no departure date",
            "Every deadline in this tool is counted backwards from the "
            "departure date. Without it there is no way to know whether the "
            "visa can arrive in time.",
            "Add 'Departure: YYYY-MM-DD' to the [Trip] section.")
        return

    if departure < today:
        add(ctx, "departure_in_past", "high", "timing_processing",
            "Departure date is in the past",
            "Departure %s, today %s" % (departure, today),
            "This brief is about a trip that already happened, or the dates "
            "are wrong. Either way every deadline below is meaningless.",
            "Update the year, or archive this brief as a record of a past "
            "trip.")
        return

    days_left = days_between(today, departure)

    if days_left is not None and days_left <= 14:
        add(ctx, "departure_very_soon", "medium", "timing_processing",
            "Departure is %d days away" % days_left,
            "Departure %s, today %s" % (departure, today),
            "A consular visa in this window is close to impossible, and even "
            "an e-visa can take a few days to be reviewed.",
            "Check whether expedited processing is offered and be honest about "
            "the risk of flying on a one-way ticket without approval.",
            "trip")

    # Visa application deadlines, one per visa-needing country.
    for req in ctx["requirements"]:
        if req["requirement"] not in ("visa_required", "evisa", "eta"):
            continue
        country = COUNTRIES.get(req["country_code"])
        if not country:
            continue
        low, high = country["processing"]
        courier = country["courier_days"]
        buffer = 3 if req["requirement"] == "evisa" else 7
        need = high + courier + buffer
        if req["kind"] == "transit":
            anchor = None
            for stop in transit:
                if stop["code"] == req["country_code"]:
                    anchor = stop.get("arrive")
            if not anchor:
                continue
        else:
            anchor = departure
        apply_by = anchor - timedelta(days=need)
        req["apply_by"] = apply_by.isoformat()
        req["processing_days"] = need
        req["processing_range"] = [low, high]

        ctx["deadlines"].append({
            "date": apply_by.isoformat(),
            "label": "Apply for the %s" % (country["name"] + (
                " authorisation" if req["requirement"] == "eta" else
                " e-visa" if req["requirement"] == "evisa" else " visa")),
            "detail": "%s needs %d to %d working days%s. Apply by %s to leave "
                      "a %d day buffer for delivery."
                      % (req["traveller"], low, high,
                         " plus %d days for the passport to be couriered back"
                         % courier if courier else "",
                         apply_by.isoformat(), buffer),
            "kind": "visa",
            "done": False,
        })

        if apply_by < today:
            add(ctx, "visa_window_closed", "critical", "timing_processing",
                "The window to apply for the %s visa has closed"
                % country["name"],
                "Apply by %s, today %s" % (apply_by, today),
                "Even the fastest realistic processing plus courier time "
                "does not fit before departure. Booking a non-refundable "
                "flight now risks being stopped.",
                "Either find expedited processing, change the travel date, or "
                "change the route to avoid the visa requirement.", req["traveller"])
        elif days_between(today, apply_by) is not None and \
                days_between(today, apply_by) <= 7:
            add(ctx, "visa_window_tight", "high", "timing_processing",
                "Less than a week to apply for the %s visa" % country["name"],
                "Apply by %s, today %s" % (apply_by, today),
                "Consular appointments, biometric enrolment and courier "
                "delivery all sit inside this window. Any delay, and the "
                "approval arrives after you have already left.",
                "Start the application today and pay for the fastest "
                "processing you can get.", req["traveller"])

    # Arrival card windows.
    for dest in destinations:
        country = COUNTRIES.get(dest["code"])
        if not country or not country.get("arrival_card"):
            continue
        card = country["arrival_card"]
        arrive = dest.get("arrive")
        if not arrive:
            continue
        window = card.get("window")
        if window == "3_days":
            opens = arrive - timedelta(days=3)
            closes = arrive
        elif window == "recommended":
            opens = departure - timedelta(days=30)
            closes = departure
        else:
            opens = departure - timedelta(days=30)
            closes = departure
        ctx["deadlines"].append({
            "date": opens.isoformat(),
            "label": "File the %s" % card["name"],
            "detail": "The %s can be filed from %s and must be filed before "
                      "arrival on %s."
                      % (card["name"], opens.isoformat(), arrive.isoformat()),
            "kind": "arrival_card",
            "done": False,
        })
        if window == "recommended":
            if today >= opens:
                add(ctx, "arrival_card_due_now", "low", "entry_health",
                    "File the %s" % card["name"],
                    "File from %s, arrival %s" % (opens.isoformat(),
                                                 arrive.isoformat()),
                    "It is optional but it turns the arrival form into a "
                    "two minute job at the airport instead of a queue.",
                    "File it before you leave home.", dest["code"])
            continue
        if today > closes:
            add(ctx, "arrival_card_window_passed", "high", "entry_health",
                "The %s window has closed" % card["name"],
                "Window closed %s, today %s" % (closes, today),
                "This form cannot be filed after the fact, and border "
                "officers in several countries now query the data against "
                "the carrier manifest.",
                "File it now if the trip is still ahead, or accept that the "
                "entry may be slower.", dest["code"])
        elif today < opens:
            add(ctx, "arrival_card_not_open_yet", "info", "entry_health",
                "The %s cannot be filed yet" % card["name"],
                "Opens %s, today %s" % (opens, today),
                "Filing early is rejected by the system. Set a reminder for "
                "%s, three days before arrival." % opens.isoformat(),
                dest["code"])
        elif card.get("window") == "3_days":
            add(ctx, "arrival_card_due_now", "high", "entry_health",
                "The %s is due now" % card["name"],
                "Window %s to %s" % (opens.isoformat(), closes.isoformat()),
                "You are inside the filing window. It takes a few minutes and "
                "a phone photo of the passport.",
                "File it today and screenshot the confirmation.", dest["code"])

    # Travelling on a one-way ticket without a visa in hand.
    if ctx["documents"].get("return ticket") and             str(ctx["documents"].get("return ticket")).lower() in ("no", "none"):
        add(ctx, "one_way_no_visa", "medium", "timing_processing",
            "One-way ticket with no visa held",
            "Return ticket: no",
            "Border officers use the return ticket as evidence that you will "
            "leave. Without it they may hold you for hours or refuse entry.",
            "Book a return ticket, or carry a printed onward itinerary.",
            "trip")


# ----------------------------------------------------------------------
# Documents and money
# ----------------------------------------------------------------------

def document_rules(ctx):
    docs = ctx["documents"]
    departure = ctx["departure"]
    ret = ctx["return_date"]
    destinations = ctx["destinations"]
    travellers = ctx["travellers"]

    needs_visa_docs = any(r["requirement"] in ("visa_required", "evisa")
                          for r in ctx["requirements"])
    needs_insurance = any(COUNTRIES.get(r["country_code"], {}).get(
        "insurance_required") for r in ctx["requirements"] if r["country_code"])

    # Travel insurance.
    insurance = docs.get("insurance")
    if not insurance:
        add(ctx, "no_insurance", "high" if needs_insurance else "medium",
            "documents_money",
            "No travel insurance in the brief",
            "The [Documents] section has no insurance line",
            "Schengen entry demands medical cover of at least EUR 30,000 and "
            "many consulates want the certificate with the application. "
            "Without it you can be refused entry, and one emergency abroad "
            "costs more than a year of premiums.",
            "Buy a policy that covers medical treatment, trip cancellation "
            "and the whole travel window, and add the certificate to the "
            "brief.", "trip")
    else:
        text = " ".join(docs.get("insurance_cells", [])) if False else ""
        cells = ctx["document_cells"].get("insurance", [])
        joined = " | ".join(cells)
        amount = parse_amount(joined)
        currency = detect_currency(joined)
        if needs_insurance:
            required = 30000
            if amount is None:
                add(ctx, "insurance_amount_unknown", "medium",
                    "documents_money",
                    "Insurance cover amount not stated",
                    "Insurance: %s" % joined,
                    "A Schengen visa is refused unless the policy shows at "
                    "least EUR 30,000 of medical cover for the whole stay. A "
                    "policy with an unstated limit cannot be checked at the "
                    "counter.",
                    "State the coverage amount and the currency on the "
                    "certificate and check it against the destination "
                    "minimum.", "trip")
            elif currency in ("USD", "CAD", "AUD", "NZD"):
                add(ctx, "insurance_currency_check", "medium", "documents_money",
                    "Insurance is not denominated in euros",
                    "Insurance: %s" % joined,
                    "The requirement is EUR 30,000. A USD policy of the same "
                    "number is worth roughly a quarter less, and an officer "
                    "checking the certificate will not do the conversion "
                    "for you.",
                    "Confirm the EUR equivalent of the cover meets the "
                    "minimum, or buy an EUR-denominated policy.", "trip")
            elif amount < required:
                add(ctx, "insurance_cover_too_low", "critical",
                    "documents_money",
                    "Insurance cover is below the required minimum",
                    "Insurance: %s" % joined,
                    "Entry to the Schengen area requires medical insurance of "
                    "at least EUR 30,000. Cover of %s is short of that and "
                    "the visa or entry will be refused."
                    % (joined or "the stated amount"),
                    "Increase the cover to at least EUR 30,000 for the full "
                    "stay, including the transfer days on either side.",
                    "trip")
        # Policy dates versus the trip dates.
        date_match = None
        for cell in cells:
            d = parse_date(cell)
            if d:
                date_match = d
                break
        if date_match and departure:
            span = " ".join(cells)
            if " to " not in span.lower() and " - " not in span:
                add(ctx, "insurance_dates_unclear", "medium", "documents_money",
                    "Insurance validity dates are not clear",
                    "Insurance: %s" % joined,
                    "Cover that starts after you land, or ends before you fly "
                    "home, leaves the gap that matters.",
                    "Write the start and end dates explicitly, with the "
                    "policy covering every travel day including the "
                    "airport transfer days.", "trip")

    # Proof of funds.
    funds_country = None
    for dest in destinations:
        country = COUNTRIES.get(dest["code"])
        if country and country.get("funds"):
            funds_country = country
            break
    if funds_country:
        currency, amount = funds_country["funds"]
        evidence = docs.get("proof of funds") or docs.get("bank statements") or ""
        if not evidence:
            add(ctx, "no_proof_of_funds", "high", "documents_money",
                "No proof of funds for a destination that asks for it",
                "%s may ask for %s %s on arrival"
                % (funds_country["name"], currency, amount),
                "Border officers at this destination have been known to ask "
                "for cash, a bank balance or an onward ticket before they "
                "wave you through.",
                "Carry a bank statement or card statement showing a balance "
                "well above the threshold, plus the onward booking.",
                funds_country["code"])
        else:
            cells = ctx["document_cells"].get("proof of funds", []) or \
                ctx["document_cells"].get("bank statements", [])
            joined = " | ".join(cells)
            stated = parse_amount(joined)
            if stated is not None and stated < amount:
                add(ctx, "proof_of_funds_low", "high", "documents_money",
                    "Stated funds are below the destination threshold",
                    "Proof of funds: %s" % joined,
                    "%s expects about %s %s of funds or a card balance you can "
                    "show at the border." % (funds_country["name"], currency,
                                             amount),
                    "Bring a balance well clear of the threshold, or use a "
                    "card with available credit as the backup.",
                    funds_country["code"])

    # Bank statement age.
    bank = docs.get("bank statements")
    if bank:
        cells = ctx["document_cells"].get("bank statements", [])
        joined = " | ".join(cells)
        d = parse_date(joined)
        if d and departure:
            age = days_between(d, departure)
            if age is not None and age > 180:
                add(ctx, "bank_statements_old", "high", "documents_money",
                    "Bank statements are more than six months old",
                    "Bank statements dated %s for a %s trip" % (d, departure),
                    "Consulates want statements issued within the last three "
                    "to six months. Older statements are rejected, which "
                    "means a second appointment and more weeks.",
                    "Order fresh statements from the bank a week before the "
                    "application date.", "trip")
            elif age is not None and age < 0:
                add(ctx, "bank_statements_future", "medium", "documents_money",
                    "Bank statement date is after the trip",
                    "Bank statements dated %s for a %s trip" % (d, departure),
                    "A statement dated after the trip cannot support a "
                    "financial position before it.",
                    "Correct the date in the brief.", "trip")

    # Photos.
    photos = docs.get("photo") or docs.get("photos")
    if photos:
        cells = ctx["document_cells"].get("photo", []) or \
            ctx["document_cells"].get("photos", [])
        joined = " | ".join(cells)
        d = parse_date(joined)
        if d and departure:
            age = days_between(d, departure)
            if age is not None and age > 180:
                add(ctx, "photos_stale", "medium", "documents_money",
                    "Passport photos are more than six months old",
                    "Photos dated %s for a %s trip" % (d, departure),
                    "Consulates reject photos older than six months because "
                    "they cannot match the current appearance.",
                    "Retake the photos against a white background, neutral "
                    "expression, no shadow.", "trip")
    elif needs_visa_docs:
        add(ctx, "no_photos", "high", "documents_money",
            "No passport photos listed for a visa application",
            "The [Documents] section has no photo line",
            "Every consular and e-visa application asks for a photo that "
            "matches the passport photograph. Missing photos is a "
            "rejection reason you can fix in a day.",
            "Get two photos taken now, correct size and background for the "
            "destination.", "trip")

    # Supporting documents that a visa application expects.
    if needs_visa_docs:
        expected = [
            ("accommodation", "high",
             ("hotel booking", "hotel bookings", "accommodation",
              "accommodation booking", "booking"),
             "Where you are staying is asked for on the form and checked at "
             "the border."),
            ("return ticket", "high",
             ("return ticket", "onward ticket", "itinerary"),
             "The ticket out is the evidence that you will leave."),
            ("employment", "medium",
             ("employment letter", "employment", "employer letter",
              "work letter", "leave letter"),
             "Consulates often want proof that you will go back to work."),
            ("invitation", "low",
             ("invitation letter", "invitation", "host letter"),
             "Only needed if you are staying with someone rather than in a "
             "hotel."),
        ]
        for label, severity, keys, why in expected:
            if any(k in docs for k in keys):
                continue
            add(ctx, "missing_support_doc", severity, "documents_money",
                "Missing %s" % label.replace("_", " "),
                "No %s line in [Documents]" % label,
                why + " The consular file is judged as a set, and one "
                "missing supporting document turns a routine application "
                "into a second one.",
                "Add the %s to the document list before you book the "
                "appointment." % label.replace("_", " "), "trip")

    # Name matching between passport and bookings.
    names = []
    for trav in travellers:
        if trav.get("name"):
            names.append(trav["name"])
    booking_name = docs.get("booking name")
    if booking_name and names:
        bn = _norm_key(booking_name)
        for full in names:
            parts = [p for p in _norm_key(full).split(" ") if p]
            surname = parts[-1] if parts else ""
            first = parts[0] if parts else ""
            if surname and bn and surname not in bn and bn not in full.lower():
                add(ctx, "name_mismatch", "high", "documents_money",
                    "Name on the booking does not match the passport",
                    "Booking name %s against passport name %s"
                    % (booking_name, full),
                    "The name on the ticket, the visa application and the "
                    "passport has to match. A middle name dropped from one "
                    "form and not the others is the classic refusal.",
                    "Enter the name exactly as it appears in the machine "
                    "readable line of the passport, including middle names.",
                    full)

    # Copy the passport.
    if not docs.get("passport copy") and not docs.get("copies"):
        add(ctx, "no_passport_copy", "low", "documents_money",
            "No photocopy or scan of the passport",
            "No passport copy in [Documents]",
            "A paper copy of the passport, the visa and the insurance "
            "certificate saves a very bad morning if the originals are "
            "lost or stolen abroad.",
            "Make a paper copy of the identity page, the visa page and the "
            "insurance certificate, keep them apart from the originals.",
            "trip")

    # Copies per traveller.
    if len(travellers) > 1:
        add(ctx, "copies_per_traveller", "low", "documents_money",
            "Group of %d travellers" % len(travellers),
            "%d travellers listed" % len(travellers),
            "Each traveller needs their own copy set. One shared folder of "
            "photocopies is how a group discovers at the counter that one "
            "passport never got copied.",
            "Make a separate copy pack per traveller and check every pack "
            "against the traveller list before you fly.", "group")

    # Vaccine certificate copy.
    if docs.get("vaccination certificate") and not docs.get("vaccine copy"):
        add(ctx, "no_vaccine_copy", "low", "documents_money",
            "No copy of the vaccination certificate",
            "Vaccination certificate listed but not copied",
            "The original yellow fever certificate is often kept by a clinic "
            "in another country, and a border officer wants to see the stamp "
            "on the certificate.",
            "Carry a colour copy of the certificate alongside the original.",
            "trip")


# ----------------------------------------------------------------------
# Entry and health
# ----------------------------------------------------------------------

def entry_health_rules(ctx):
    destinations = ctx["destinations"]
    transit = ctx["transit"]
    travellers = ctx["travellers"]
    docs = ctx["documents"]
    today = ctx["today"]
    departure = ctx["departure"]

    # Yellow fever.
    endemic_leg = None
    for stop in list(destinations) + list(transit):
        country = COUNTRIES.get(stop["code"])
        if country and country["code"] in YF_ENDEMIC:
            endemic_leg = stop
            break
    needs_yf = False
    for dest in destinations:
        country = COUNTRIES.get(dest["code"])
        if country and (country["code"] in YF_REQUIRED_DESTINATIONS
                        or country.get("yellow_fever")):
            needs_yf = True
            break

    cert = docs.get("vaccination certificate") or docs.get("yellow fever")
    if endemic_leg and needs_yf:
        if not cert:
            add(ctx, "yellow_fever_missing", "critical", "entry_health",
                "Yellow fever certificate missing on a route that needs one",
                "Travel includes %s and the destination requires a yellow "
                "fever certificate" % (endemic_leg.get("raw") or "an endemic area"),
                "A yellow fever certificate is one of the few documents a "
                "border officer can refuse entry over without any discretion. "
                "The certificate must be on the original international "
                "certificate form.",
                "Get vaccinated at an approved centre and carry the original "
                "certificate, not a photo of it.", "trip")
        else:
            cells = ctx["document_cells"].get(
                "vaccination certificate", []) or \
                ctx["document_cells"].get("yellow fever", [])
            joined = " | ".join(cells)
            d = parse_date(joined)
            if d and departure:
                gap = days_between(d, departure)
                if gap is not None and 0 <= gap < 10:
                    add(ctx, "yellow_fever_too_soon", "high", "entry_health",
                        "Yellow fever certificate is not valid yet",
                        "Vaccinated %s, travelling %s" % (d, departure),
                        "The certificate only becomes valid ten days after the "
                        "first dose. Travelling before then means the "
                        "certificate is worthless at the border.",
                        "Either shift the trip ten days later or accept that "
                        "the certificate will not be accepted.", "trip")
                elif gap is not None and gap > 3650:
                    add(ctx, "yellow_fever_stale", "medium", "entry_health",
                        "Yellow fever certificate is over ten years old",
                        "Vaccinated %s, travelling %s" % (d, departure),
                        "A yellow fever certificate is valid for the life of "
                        "the person, but only if it is the original "
                        "certificate with a matching number on the "
                        "certificate. A card from a clinic is not the same "
                        "document.",
                        "Check the certificate is the international yellow "
                        "fever certificate with a stamp and number.", "trip")

    # Polio certificate.
    polio_leg = None
    for stop in list(destinations) + list(transit):
        country = COUNTRIES.get(stop["code"])
        if country and country["code"] in POLIO_COUNTRIES:
            polio_leg = stop
            break
    if polio_leg:
        add(ctx, "polio_certificate", "medium", "entry_health",
            "Polio certificate may be required",
            "The route includes %s"
            % (polio_leg.get("raw") or "a polio-affected country"),
            "Travellers arriving from a country where polio is present, and "
            "travellers who will spend more than four weeks in one, can be "
            "asked for a polio vaccination certificate.",
            "Check the requirement for your specific route and carry the "
            "certificate if it applies.", "trip")

    # Visa on arrival cash.
    for req in ctx["requirements"]:
        if req["requirement"] != "voa":
            continue
        country = COUNTRIES.get(req["country_code"])
        if not country:
            continue
        add(ctx, "voa_cash", "medium", "entry_health",
            "Bring cash for the %s visa on arrival fee" % country["name"],
            "%s passport entering %s" % (req["nationality"], country["name"]),
            "The fee is usually paid at the border and card acceptance is not "
            "guaranteed, particularly outside the main terminals.",
            "Carry the fee in local cash plus a card as backup, in a document "
            "wallet that does not have to be opened at a public counter.",
            req["traveller"])

    # Return ticket and accommodation for visa-free destinations.
    if not docs.get("return ticket") and not docs.get("onward ticket"):
        add(ctx, "no_return_ticket", "medium", "entry_health",
            "No return or onward ticket listed",
            "The [Documents] section has no return ticket line",
            "Even where no visa is needed, a ticket out is the easiest proof "
            "to the officer that you are leaving.",
            "Add the return booking reference to the document list.",
            "trip")

    if not any(k in docs for k in ("accommodation", "hotel booking",
                                   "hotel bookings", "booking")):
        add(ctx, "no_accommodation_proof", "medium", "entry_health",
            "No accommodation proof listed",
            "The [Documents] section has no hotel or accommodation line",
            "Asking for the address you are staying at is routine, and a "
            "screenshot of the booking confirmation settles it in seconds.",
            "Save the booking confirmation offline as a PDF and a "
            "screenshot.", "trip")

    # Arriving too early or too late in the day is not checked, but a
    # traveller with no passport details at all is.
    for trav in travellers:
        if not trav.get("passport_no") and not trav.get("expires"):
            continue
    if travellers and not any(t.get("dob") for t in travellers):
        add(ctx, "no_dob", "info", "entry_health",
            "No date of birth recorded",
            "No DOB column in [Passports]",
            "Age decides several things: child consent rules, some visa "
            "categories and the length of stay you can use.",
            "Add the DOB column so the child and consent rules can be "
            "checked.", "group")


def all_rules(ctx):
    passport_rules(ctx)
    visa_rules(ctx)
    timing_rules(ctx)
    document_rules(ctx)
    entry_health_rules(ctx)
