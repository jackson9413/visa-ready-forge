"""Reference data for visa-ready-forge.

Everything here is a PLANNING SNAPSHOT, not legal advice. The engine always
tells the user to confirm with the official embassy or consulate site before
booking anything non-refundable.

Requirement codes
-----------------
visa_free    : enter without a visa (stay limited, see stay_days)
eta          : pre-travel authorisation (ETA / ETIAS / eVisitor / K-ETA / eTA)
evisa        : electronic visa applied for and issued online
voa          : visa on arrival at the border
visa_required: consular visa, passport usually has to be couriered
check        : the built-in data does not cover this pair - verify by hand
restricted   : entry not permitted for this passport without a special permit
"""

SNAPSHOT = "2026-12"

NATIONALITIES = {
    "US": "United States",
    "CA": "Canada",
    "GB": "United Kingdom",
    "IE": "Ireland",
    "AU": "Australia",
    "NZ": "New Zealand",
    "DE": "Germany",
    "FR": "France",
    "ES": "Spain",
    "IT": "Italy",
    "NL": "Netherlands",
    "PT": "Portugal",
    "SE": "Sweden",
    "CH": "Switzerland",
    "JP": "Japan",
    "KR": "South Korea",
    "SG": "Singapore",
    "IN": "India",
    "CN": "China",
    "BR": "Brazil",
    "MX": "Mexico",
    "ZA": "South Africa",
    "AE": "United Arab Emirates",
    "TR": "Turkiye",
    "KE": "Kenya",
    "NG": "Nigeria",
    "TZ": "Tanzania",
}

REQUIREMENT_LABELS = {
    "visa_free": "no visa needed",
    "eta": "electronic travel authorisation required",
    "evisa": "e-visa required (apply online)",
    "voa": "visa on arrival",
    "visa_required": "consular visa required",
    "check": "requirement not in the built-in data - verify",
    "restricted": "not admitted without a special permit",
}

DEFAULT_STAY_DAYS = 90

# Countries whose passports are visa-exempt for the Schengen area.
SCHENGEN_EXEMPT = ["US", "CA", "GB", "AU", "NZ", "IE", "JP", "KR", "SG", "MX", "ZA"]

# Countries whose nationals need a Schengen visa.
SCHENGEN_VISA = ["IN", "CN", "BR", "TR", "AE", "NG"]


def _schengen():
    visa = {}
    for n in SCHENGEN_VISA:
        visa[n] = "visa_required"
    return {
        "code": "schengen",
        "name": "Schengen area (EU plus Iceland, Norway and Switzerland)",
        "region": "Europe",
        "validity_months": 3,
        "stay_days": 90,
        "visa": visa,
        "default": "visa_free",
        "processing": (15, 30),
        "courier_days": 4,
        "insurance_required": 30000,
        "insurance_currency": "EUR",
        "arrival_card": None,
        "yellow_fever": True,
        "notes": (
            "Passport must be valid at least 3 months after the planned "
            "departure from the Schengen area and issued within the last 10 "
            "years. Medical insurance of at least EUR 30,000 is mandatory "
            "for the visa and for entry. ETIAS is expected to become "
            "mandatory - check whether it is live for your date."
        ),
    }


def _country(code, name, region, validity=6, stay=90, visa=None,
             default="visa_free", processing=(3, 7), courier=0, insurance=0,
             insurance_currency="EUR", arrival_card=None, yellow_fever=True,
             funds=None, notes="", transit_note=""):
    return {
        "code": code,
        "name": name,
        "region": region,
        "validity_months": validity,
        "stay_days": stay,
        "visa": visa or {},
        "default": default,
        "processing": processing,
        "courier_days": courier,
        "insurance_required": insurance,
        "insurance_currency": insurance_currency,
        "arrival_card": arrival_card,
        "yellow_fever": yellow_fever,
        "funds": funds,
        "notes": notes,
        "transit_note": transit_note,
    }


COUNTRIES = {}

COUNTRIES["schengen"] = _schengen()

COUNTRIES["japan"] = _country(
    "japan", "Japan", "Asia", 6, 90,
    visa={"IN": "evisa", "CN": "visa_free"},
    default="visa_free", processing=(5, 10),
    arrival_card={"name": "Visit Japan Web", "window": "recommended",
                  "due": "before_arrival"},
    funds=("JPY", 30000),
    notes=("90 days visa-free for most passports. Chinese and Indian "
           "travellers have their own arrangements - check."),
    transit_note="No transit visa needed for the nationalities in this tool.")

COUNTRIES["south-korea"] = _country(
    "south-korea", "South Korea", "Asia", 6, 90,
    visa={"IN": "evisa", "CN": "visa_required", "BR": "visa_free",
          "ZA": "visa_free"},
    default="visa_free", processing=(4, 8),
    arrival_card={"name": "K-ETA", "window": "before_departure",
                  "due": "before_departure"},
    notes=("90 days visa-free for many passports. K-ETA is required for some "
           "visa-exempt travellers - check your nationality."))

COUNTRIES["thailand"] = _country(
    "thailand", "Thailand", "Asia", 6, 60,
    visa={"IN": "evisa", "CN": "visa_required", "ZA": "visa_free"},
    default="visa_free", processing=(3, 7),
    arrival_card={"name": "Thailand Digital Arrival Card (TDAC)",
                  "window": "3_days", "due": "arrival_minus_3"},
    funds=("THB", 50000),
    notes=("60 days visa-free for most passports. The TDAC must be filed "
           "within 3 days before arrival. Border officers may ask for proof "
           "of funds or onward travel."))

COUNTRIES["vietnam"] = _country(
    "vietnam", "Vietnam", "Asia", 6, 90,
    default="evisa", processing=(3, 5),
    notes=("The e-visa covers almost every nationality for 90 days and is "
           "the normal route - a paper visa is rarely needed."))

COUNTRIES["singapore"] = _country(
    "singapore", "Singapore", "Asia", 6, 90,
    visa={"IN": "voa", "CN": "visa_free"},
    default="visa_free", processing=(3, 5),
    arrival_card={"name": "SG Arrival Card", "window": "3_days",
                  "due": "arrival_minus_3"},
    notes=("30 days visa-free for ASEAN passport holders, 90 days for most "
           "others. The SG Arrival Card must be filed within 3 days before "
           "arrival."))

COUNTRIES["indonesia"] = _country(
    "indonesia", "Indonesia", "Asia", 6, 30,
    visa={"IN": "evisa", "CN": "evisa"},
    default="voa", processing=(2, 5),
    arrival_card={"name": "All Indonesia arrival declaration",
                  "window": "3_days", "due": "arrival_minus_3"},
    funds=("USD", 500),
    notes=("Visa on arrival (e-VOA) is the normal route. The arrival "
           "declaration must be filed within 3 days before arrival."))

COUNTRIES["malaysia"] = _country(
    "malaysia", "Malaysia", "Asia", 6, 90,
    visa={"IN": "evisa", "CN": "visa_required"},
    default="visa_free", processing=(3, 7),
    arrival_card={"name": "Malaysia Digital Arrival Card (MDAC)",
                  "window": "3_days", "due": "arrival_minus_3"},
    notes=("90 days visa-free for most passports. MDAC is required within 3 "
           "days before arrival for almost every traveller."))

COUNTRIES["uae"] = _country(
    "uae", "United Arab Emirates", "Middle East", 6, 90,
    visa={"IN": "evisa", "CN": "visa_free"},
    default="visa_free", processing=(3, 7),
    notes=("Visa-free for most passports; the UAE e-visa route is open to "
           "Indian passport holders for tourism and transit."))

COUNTRIES["turkey"] = _country(
    "turkey", "Turkiye", "Middle East", 6, 90,
    visa={"IN": "evisa", "CN": "visa_required"},
    default="visa_free", processing=(3, 5),
    notes=("e-Visa for Indian nationals who already hold a valid Schengen, US "
           "or UK visa; otherwise a consular visa. The passport must be "
           "valid 120 days beyond the trip."))

COUNTRIES["india"] = _country(
    "india", "India", "Asia", 6, 60,
    visa={"US": "voa", "CA": "voa", "GB": "voa", "AU": "voa", "IE": "voa",
          "DE": "voa", "FR": "voa", "ES": "voa", "IT": "voa", "NL": "voa",
          "PT": "voa", "SE": "voa", "CH": "voa", "JP": "voa", "KR": "voa",
          "SG": "voa", "NZ": "voa", "BR": "evisa", "CN": "evisa",
          "ZA": "evisa", "AE": "evisa", "TR": "evisa", "MX": "evisa"},
    default="evisa", processing=(4, 10),
    insurance=30000, insurance_currency="EUR",
    notes=("The e-Tourist visa (or the e-Tourist VOA) is the normal route and "
           "needs travel insurance of at least EUR 30,000, two blank pages "
           "and a photo taken in the last 3 months."))

COUNTRIES["china"] = _country(
    "china", "China", "Asia", 6, 30,
    visa={"DE": "visa_free", "FR": "visa_free", "ES": "visa_free",
          "IT": "visa_free", "NL": "visa_free", "JP": "visa_free",
          "KR": "visa_free", "SG": "visa_free", "BR": "evisa",
          "IN": "evisa", "ZA": "evisa", "AE": "evisa", "TR": "evisa",
          "MX": "evisa", "US": "visa_required", "CA": "visa_required",
          "GB": "visa_required", "AU": "visa_required",
          "NZ": "visa_required", "CH": "visa_required",
          "SE": "visa_required", "IE": "visa_required"},
    default="visa_required", processing=(7, 15), courier=4,
    notes=("Unilateral visa-free short stays for many European and Asian "
           "passports (about 30 days). Others need a Chinese visa or e-visa, "
           "and the passport must stay valid for the whole stay."))

COUNTRIES["hong-kong"] = _country(
    "hong-kong", "Hong Kong SAR", "Asia", 6, 90,
    visa={"CN": "visa_free", "IN": "visa_free"},
    default="visa_free", processing=(1, 3),
    notes=("90 days visa-free for most passports. Mainland Chinese "
           "travellers normally enter on a Mainland Travel Permit, not a "
           "Hong Kong visa."))

COUNTRIES["taiwan"] = _country(
    "taiwan", "Taiwan", "Asia", 6, 90,
    visa={"IN": "visa_required", "CN": "visa_required", "BR": "check",
          "ZA": "check"},
    default="visa_free", processing=(5, 12), courier=4,
    notes=("90 days visa-free for most passports. Indian and Chinese "
           "passport holders normally need a visa - verify the landing-visa "
           "rules for your passport."))

COUNTRIES["uk"] = _country(
    "uk", "United Kingdom", "Europe", 0, 180,
    visa={"US": "eta", "CA": "eta", "AU": "eta", "NZ": "eta",
          "SG": "eta", "KR": "eta", "MX": "visa_free", "JP": "visa_required",
          "IN": "visa_required", "CN": "visa_required", "BR": "visa_required",
          "ZA": "visa_required", "TR": "visa_required", "AE": "visa_required",
          "DE": "visa_free", "FR": "visa_free", "ES": "visa_free",
          "IT": "visa_free", "NL": "visa_free", "PT": "visa_free",
          "SE": "visa_free", "CH": "visa_free", "IE": "visa_free"},
    default="visa_free", processing=(15, 21), courier=4,
    arrival_card={"name": "UK Electronic Travel Authorisation (ETA)",
                  "window": "before_departure", "due": "before_departure"},
    notes=("The passport must be valid for the whole stay - the UK does not "
           "apply a 6-month rule. An ETA covers a visit, not a residence."))

COUNTRIES["ireland"] = _country(
    "ireland", "Ireland", "Europe", 3, 90,
    visa={"DE": "visa_free", "FR": "visa_free", "ES": "visa_free",
          "IT": "visa_free", "NL": "visa_free", "PT": "visa_free",
          "SE": "visa_free", "CH": "visa_free", "IE": "visa_free",
          "US": "visa_free", "CA": "visa_free", "GB": "visa_free",
          "AU": "visa_free", "NZ": "visa_free", "JP": "visa_free",
          "KR": "visa_free", "SG": "visa_free", "MX": "visa_free",
          "IN": "visa_required", "CN": "visa_required",
          "BR": "visa_required", "ZA": "check"},
    default="visa_free", processing=(15, 30), courier=4,
    notes=("A Short Stay Visa Waiver Programme runs with the UK, so a "
           "British visa can also cover a short Irish visit. Passport valid "
           "3 months past the departure date."))

COUNTRIES["iceland"] = _country(
    "iceland", "Iceland", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply, including the EUR 30,000 insurance rule.")

COUNTRIES["norway"] = _country(
    "norway", "Norway", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply, including the EUR 30,000 insurance rule.")

COUNTRIES["switzerland"] = _country(
    "switzerland", "Switzerland", "Europe", 6, 90,
    visa={"DE": "visa_free", "FR": "visa_free", "ES": "visa_free",
          "IT": "visa_free", "NL": "visa_free", "PT": "visa_free",
          "SE": "visa_free", "CH": "visa_free", "IE": "visa_free",
          "US": "visa_free", "CA": "visa_free", "GB": "visa_free",
          "AU": "visa_free", "NZ": "visa_free", "JP": "visa_free",
          "KR": "visa_free", "SG": "visa_free", "MX": "visa_free",
          "IN": "visa_required", "CN": "visa_required",
          "BR": "visa_required", "ZA": "check"},
    default="visa_free", processing=(15, 30), courier=4,
    notes=("Swiss rules, not Schengen, but the 6-month passport rule and "
           "the EUR 30,000 insurance requirement are the same in practice."))

COUNTRIES["austria"] = _country(
    "austria", "Austria", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["portugal"] = _country(
    "portugal", "Portugal", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["germany"] = _country(
    "germany", "Germany", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["france"] = _country(
    "france", "France", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["italy"] = _country(
    "italy", "Italy", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["spain"] = _country(
    "spain", "Spain", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["netherlands"] = _country(
    "netherlands", "Netherlands", "Europe", 3, 90, default="visa_free",
    processing=(15, 30), courier=4, insurance=30000,
    notes="Schengen visa rules apply.")

COUNTRIES["canada"] = _country(
    "canada", "Canada", "North America", 6, 180,
    visa={"IN": "visa_required", "CN": "visa_required", "BR": "visa_required",
          "ZA": "visa_required", "TR": "visa_required", "AE": "visa_required",
          "JP": "visa_free", "KR": "visa_free", "SG": "visa_free",
          "MX": "visa_free", "DE": "visa_free", "FR": "visa_free",
          "ES": "visa_free", "IT": "visa_free", "NL": "visa_free",
          "PT": "visa_free", "SE": "visa_free", "CH": "visa_free",
          "IE": "visa_free", "US": "visa_free", "GB": "visa_free",
          "AU": "visa_free", "NZ": "visa_free"},
    default="visa_free", processing=(3, 10),
    arrival_card={"name": "Canadian eTA", "window": "before_departure",
                  "due": "before_departure"},
    notes=("Visa-exempt travellers arriving by air need an eTA; the same "
           "travellers arriving by land do not."))

COUNTRIES["usa"] = _country(
    "usa", "United States", "North America", 6, 180,
    visa={"US": "visa_free", "GB": "eta", "IE": "eta", "DE": "eta",
          "FR": "eta", "ES": "eta", "IT": "eta", "NL": "eta",
          "PT": "eta", "SE": "eta", "CH": "eta", "AU": "eta",
          "NZ": "eta", "JP": "eta", "KR": "eta", "SG": "eta",
          "BR": "eta", "MX": "eta", "TR": "visa_required",
          "IN": "visa_required", "CN": "visa_required",
          "ZA": "visa_required", "AE": "visa_required"},
    default="visa_required", processing=(30, 120), courier=5,
    arrival_card={"name": "CBP declaration", "window": "before_departure",
                  "due": "before_departure"},
    notes=("Visa waiver travellers need an ESTA. Consular applicants should "
           "assume an interview wait of several weeks."))

COUNTRIES["mexico"] = _country(
    "mexico", "Mexico", "North America", 6, 180,
    visa={"IN": "visa_required", "CN": "visa_required"},
    default="visa_free", processing=(3, 10),
    notes=("Tourist entry is visa-free for most passports. Holders of a valid "
           "US, Canadian or Schengen visa can sometimes enter on a fee "
           "without a Mexican visa - verify."))

COUNTRIES["brazil"] = _country(
    "brazil", "Brazil", "South America", 6, 90,
    visa={"US": "visa_free", "IN": "evisa", "CN": "evisa",
          "ZA": "check", "AE": "evisa", "TR": "check"},
    default="evisa", processing=(2, 5),
    notes=("The e-visa is open to nearly every nationality. US passports get "
           "90 days visa-free."))

COUNTRIES["argentina"] = _country(
    "argentina", "Argentina", "South America", 6, 90,
    visa={"US": "evisa", "GB": "evisa", "IN": "evisa", "CN": "evisa",
          "BR": "evisa", "ZA": "evisa", "AE": "evisa", "TR": "evisa"},
    default="visa_free", processing=(3, 10),
    notes=("Most passports enter visa-free for 90 days; the AVE e-visa is the "
           "route for the rest."))

COUNTRIES["chile"] = _country(
    "chile", "Chile", "South America", 6, 90,
    visa={"IN": "visa_required", "CN": "visa_required", "ZA": "check",
          "TR": "check", "AE": "check"},
    default="visa_free", processing=(3, 10),
    notes="90 days visa-free for most passports.")

COUNTRIES["peru"] = _country(
    "peru", "Peru", "South America", 6, 90,
    visa={"IN": "visa_required", "CN": "visa_required", "ZA": "check"},
    default="visa_free", processing=(3, 10), funds=("USD", 200))

COUNTRIES["colombia"] = _country(
    "colombia", "Colombia", "South America", 6, 90,
    visa={"IN": "visa_required", "CN": "visa_required", "ZA": "check"},
    default="visa_free", processing=(3, 10))

COUNTRIES["south-africa"] = _country(
    "south-africa", "South Africa", "Africa", 6, 90,
    visa={"IN": "check", "CN": "visa_required", "BR": "check",
          "NG": "visa_required"},
    default="visa_free", processing=(3, 10),
    notes=("90 days visa-free for most passports. The yellow fever "
           "certificate rules are strict for travellers arriving from "
           "endemic areas."))

COUNTRIES["tanzania"] = _country(
    "tanzania", "Tanzania", "Africa", 6, 90,
    visa={"KE": "visa_free", "UG": "visa_free", "RW": "visa_free"},
    default="evisa", processing=(3, 10),
    notes=("East African Community passports enter visa free. Most other "
           "passports use the online e-visa, and the yellow fever "
           "certificate is checked on arrival."))

COUNTRIES["pakistan"] = _country(
    "pakistan", "Pakistan", "Asia", 6, 90,
    default="visa_required", processing=(10, 21), courier=4,
    yellow_fever=True,
    notes=("Most passports need a visa arranged in advance. A polio "
           "vaccination certificate is required for travellers arriving from "
           "a polio affected country."))

COUNTRIES["afghanistan"] = _country(
    "afghanistan", "Afghanistan", "Asia", 6, 90,
    default="visa_required", processing=(10, 21), courier=4,
    yellow_fever=True,
    notes=("Visas are arranged in advance for almost every passport, and a "
           "polio certificate is checked on arrival."))

COUNTRIES["kenya"] = _country(
    "kenya", "Kenya", "Africa", 6, 90, default="eta", processing=(2, 5),
    arrival_card={"name": "Kenya Electronic Travel Authorisation (eTA)",
                  "window": "before_departure", "due": "before_departure"},
    notes=("The eTA replaced the old e-visa and must be applied for before "
           "travel, not on arrival."))

COUNTRIES["morocco"] = _country(
    "morocco", "Morocco", "Africa", 6, 90,
    visa={"IN": "check", "CN": "visa_required", "BR": "check"},
    default="visa_free", processing=(3, 10))

COUNTRIES["egypt"] = _country(
    "egypt", "Egypt", "Africa", 6, 90,
    visa={"IN": "voa", "CN": "check", "ZA": "check"},
    default="visa_free", processing=(1, 3), funds=("USD", 500))

COUNTRIES["australia"] = _country(
    "australia", "Australia", "Oceania", 6, 90,
    visa={"IN": "evisa", "CN": "visa_required", "BR": "check",
          "MX": "visa_free", "DE": "visa_free", "FR": "visa_free",
          "ES": "visa_free", "IT": "visa_free", "NL": "visa_free",
          "PT": "visa_free", "SE": "visa_free", "CH": "visa_free",
          "IE": "visa_free", "US": "eta", "GB": "eta", "CA": "eta",
          "NZ": "eta", "JP": "eta", "KR": "eta", "SG": "eta"},
    default="eta", processing=(1, 3),
    arrival_card={"name": "Australian eVisitor or ETA",
                  "window": "before_departure", "due": "before_departure"},
    notes=("Australian visas are not the same as an eVisitor - the Character "
           "Test and grants history still apply."))

COUNTRIES["new-zealand"] = _country(
    "new-zealand", "New Zealand", "Oceania", 6, 90,
    visa={"IN": "evisa", "CN": "evisa", "BR": "evisa", "AE": "check"},
    default="visa_free", processing=(1, 3),
    notes=("The NZeVisa covers India, China and others; everyone else uses "
           "the visa waiver visitor route."))

COUNTRIES["usa"]["visa"].setdefault("NG", "visa_required")
COUNTRIES["uk"]["visa"].setdefault("NG", "visa_required")
COUNTRIES["schengen"]["visa"].setdefault("NG", "visa_required")
COUNTRIES["india"]["visa"].setdefault("NG", "evisa")

SCHENGEN_MEMBERS = set([
    "schengen", "germany", "france", "italy", "spain", "portugal",
    "austria", "netherlands", "iceland", "norway",
])

# Every Schengen member state uses the same visa map as the Schengen area.
for _code in ("germany", "france", "italy", "spain", "portugal", "austria",
              "netherlands", "iceland", "norway"):
    COUNTRIES[_code]["visa"] = dict(COUNTRIES["schengen"]["visa"])

COUNTRY_ALIASES = {
    "europe": "schengen", "eu": "schengen", "european union": "schengen",
    "schengen area": "schengen", "netherlands": "netherlands",
    "holland": "netherlands", "uk": "uk", "great britain": "uk",
    "britain": "uk", "england": "uk", "united states": "usa", "us": "usa",
    "america": "usa", "republic of korea": "south-korea",
    "korea": "south-korea", "republic of china": "china",
    "turkiye": "turkey", "turkey": "turkey", "uae": "uae", "emirates": "uae",
    "hong kong": "hong-kong", "hong kong sar": "hong-kong",
    "czech republic": "schengen", "greece": "schengen", "belgium": "schengen",
    "new zealand": "new-zealand", "south korea": "south-korea",
    "united arab emirates": "uae", "hong kong sar": "hong-kong",
}

# Yellow fever endemic countries (simplified) - a certificate is needed when
# you arrive from one of these into a country that requires the certificate.
YF_ENDEMIC = {
    "kenya", "tanzania", "uganda", "ghana", "nigeria", "ethiopia",
    "dr-congo", "angola", "brazil", "bolivia", "peru", "colombia",
    "ecuador", "guyana", "suriname", "french-guiana", "guinea",
    "sierra-leone", "liberia", "cote-divoire", "burkina-faso", "mali",
    "senegal", "gambia", "cameroon", "democratic-republic-of-congo",
    "sudan", "south-sudan", "mozambique", "zambia", "zimbabwe", "malawi",
    "rwanda", "burundi", "central-african-republic", "chad", "niger",
    "benin", "togo", "cabo-verde", "sao-tome-and-principe", "ivory-coast",
    "tanzania",
}

YF_REQUIRED_DESTINATIONS = {
    "india", "thailand", "vietnam", "singapore", "indonesia", "malaysia",
    "china", "hong-kong", "taiwan", "south-korea", "japan", "south-africa",
    "kenya", "morocco", "egypt", "brazil", "peru", "bolivia", "colombia",
    "australia", "new-zealand", "schengen", "uae", "tanzania",
}

POLIO_COUNTRIES = {"afghanistan", "pakistan", "nigeria"}

# Transit rules that the engine is confident about.
TRANSIT_RULES = {
    "usa": {
        "visa_required": ["IN", "CN", "BR", "ZA", "TR", "AE"],
        "eta": ["GB", "IE", "DE", "FR", "ES", "IT", "NL", "PT", "SE", "CH",
                "AU", "CA", "NZ", "JP", "KR", "SG", "MX"],
        "note": ("Transiting the US counts as entering it. Visa waiver "
                 "travellers need an approved ESTA, everyone else needs a "
                 "visa - even if you never leave the airport."),
    },
    "singapore": {
        "visa_free": ["US", "CA", "GB", "AU", "NZ", "IE", "DE", "FR", "ES",
                      "IT", "NL", "PT", "SE", "CH", "JP", "KR", "IN", "CN",
                      "MX", "BR", "ZA", "AE", "TR"],
        "note": ("Most passports can transit Singapore without a visa for up "
                 "to 96 hours and must not collect bags or pass "
                 "immigration."),
    },
    "uk": {
        "visa_required": ["IN", "CN", "BR", "ZA", "TR", "AE", "JP"],
        "note": ("An airside transit without passing border control is "
                 "normally fine for visa-exempt travellers. Indian, Chinese "
                 "and Brazilian passports need a UK visa in all cases."),
    },
    "schengen": {
        "visa_free": ["US", "CA", "GB", "AU", "NZ", "IE", "JP", "KR", "SG",
                      "MX", "ZA"],
        "note": ("Airside transit is usually visa-free, but collecting bags "
                 "or changing terminals means clearing immigration, which "
                 "means a Schengen visa."),
    },
    "japan": {
        "visa_free": ["US", "CA", "GB", "AU", "NZ", "IE", "DE", "FR", "ES",
                      "IT", "NL", "PT", "SE", "CH", "JP", "KR", "SG", "IN",
                      "MX", "BR", "AE", "TR"],
        "note": "No transit visa needed for the nationalities in this tool.",
    },
    "canada": {
        "visa_free": ["US", "GB", "AU", "NZ", "IE", "DE", "FR", "ES", "IT",
                      "NL", "PT", "SE", "CH", "JP", "KR", "SG", "MX"],
        "note": ("Airside transit is fine for visa-exempt travellers, but an "
                 "eTA is required when you arrive by air."),
    },
}

# Documents a visa application usually needs, by requirement type.
REQUIRED_DOCUMENTS = {
    "visa_required": [
        "Application form, filled in and signed",
        "Passport valid past the visa window with 2 blank pages",
        "Passport photocopy",
        "Recent passport photos (under 6 months old)",
        "Travel insurance certificate",
        "Bank statements covering the last 3 to 6 months",
        "Proof of accommodation (hotel booking or invitation letter)",
        "Confirmed return or onward ticket",
        "Employment or study letter from your employer",
    ],
    "evisa": [
        "Online application with a photo",
        "Passport scan and a passport photo",
        "Proof of accommodation",
        "Return or onward ticket",
        "Bank statement or proof of funds",
        "Travel insurance certificate",
    ],
    "eta": [
        "Approved travel authorisation",
        "Passport matching the authorisation exactly",
        "Return or onward ticket",
    ],
    "voa": [
        "Passport valid for the stay",
        "Proof of accommodation",
        "Onward or return ticket",
        "Cash or card for the visa fee",
        "Proof of funds if the destination asks for it",
    ],
    "visa_free": [
        "Passport valid for the stay",
        "Return or onward ticket",
        "Proof of accommodation",
    ],
}

# Documents that every trip should carry, whatever the visa status.
CORE_DOCUMENTS = [
    "Passport",
    "Printed copies of the passport and visa",
    "Return or onward ticket",
    "Proof of accommodation",
    "Travel insurance certificate",
    "Emergency contact details",
    "Bank card or cash",
]

ARRIVAL_CARD_DUE = {
    "arrival_minus_3": 3,
    "before_departure": 0,
    "before_arrival": 0,
}
