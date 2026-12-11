"""Built-in sample briefs.

The dates are generated relative to today so the samples stay useful however
long after the build they are opened.
"""

from datetime import date, timedelta


def _d(base, days):
    return (base + timedelta(days=days)).isoformat()


def _samples(today=None):
    t = today or date.today()
    out = []

    out.append({
        "id": "ready_japan",
        "title": "Japan and Singapore, everything in order",
        "summary": "The control case. Two visa-free destinations, valid "
                   "passports, insurance and every supporting document in "
                   "place.",
        "profile": "general",
        "brief": """[Trip]
Title: Spring in Japan and Singapore
Purpose: tourism
Departure: %s
Return: %s

[Passports]
Name | Nationality | Passport No | Issued | Expires | DOB | Blank pages | Condition
Alex Morgan | US | 512044871 | 2021-06-02 | 2031-06-01 | 1990-04-12 | 3 | good
Priya Morgan | GB | 539120485 | 2020-11-20 | 2030-11-19 | 1992-08-30 | 2 | good

[Destinations]
Country | Arrive | Depart | Purpose
Japan | %s | %s | tourism
Singapore | %s | %s | tourism

[Transit]
Country | Arrive | Depart
Singapore | %s | %s | transit

[Documents]
Passport copy: yes
Photo: %s
Bank statements: %s
Insurance: 40000 EUR | %s to %s
Hotel bookings: yes
Return ticket: yes
Employment letter: yes
Vaccination certificate: yes
Booking name: Alex Morgan
"""
                   % (_d(t, 75), _d(t, 95), _d(t, 76), _d(t, 88),
                      _d(t, 89), _d(t, 94), _d(t, 74), _d(t, 75),
                      _d(t, -20), _d(t, -40), _d(t, 74), _d(t, 95)),
    })

    out.append({
        "id": "expired_passport",
        "title": "Passport expires mid-trip",
        "summary": "A passport that runs out before the return date. The "
                   "structural cap drags the whole review down.",
        "profile": "general",
        "brief": """[Trip]
Title: Portugal for the new year
Departure: %s
Return: %s

[Passports]
Name | Nationality | Passport No | Issued | Expires | DOB
Dana Feld | DE | L90X2231 | 2016-01-15 | %s | 1988-07-04

[Destinations]
Country | Arrive | Depart
Portugal | %s | %s

[Documents]
Insurance: 30000 EUR | %s to %s
Hotel bookings: yes
Return ticket: yes
"""
                   % (_d(t, 60), _d(t, 80), _d(t, 65), _d(t, 61), _d(t, 79),
                      _d(t, 59), _d(t, 81)),
    })

    out.append({
        "id": "tight_visa_window",
        "title": "A Schengen visa with no time left",
        "summary": "India needs a consular Schengen visa, the passport is "
                   "short on validity and the departure is three weeks out.",
        "profile": "general",
        "brief": """[Trip]
Title: Frankfurt for the trade fair
Purpose: business
Departure: %s
Return: %s

[Passports]
Name | Nationality | Passport No | Issued | Expires | DOB | Blank pages
Ravi Menon | IN | Z4410092 | 2021-02-10 | %s | 1991-12-02 | 1

[Destinations]
Country | Arrive | Depart | Purpose
Germany | %s | %s | business

[Transit]
Country | Arrive | Depart
United Arab Emirates | %s | %s | transit

[Documents]
Insurance: 20000 USD | %s to %s
Hotel bookings: yes
Return ticket: yes
Photo: %s
"""
                   % (_d(t, 21), _d(t, 26), _d(t, 40), _d(t, 22), _d(t, 25),
                      _d(t, 20), _d(t, 21), _d(t, 20), _d(t, 27),
                      _d(t, -200)),
    })

    out.append({
        "id": "transit_usa",
        "title": "Transit through the US without an ESTA",
        "summary": "A connection in the US counts as entry. A Brazilian "
                   "passport needs a US visa even to change terminals.",
        "profile": "transit_only",
        "brief": """[Trip]
Title: Tokyo via Atlanta
Departure: %s
Return: %s

[Passports]
Name | Nationality | Passport No | Issued | Expires | DOB
Bruno Reis | BR | FR998120 | 2019-05-08 | 2029-05-07 | 1985-03-19

[Destinations]
Country | Arrive | Depart
Japan | %s | %s

[Transit]
Country | Arrive | Depart
United States | %s | %s

[Documents]
Insurance: 30000 EUR | %s to %s
Hotel bookings: yes
Return ticket: yes
"""
                   % (_d(t, 55), _d(t, 70), _d(t, 56), _d(t, 69),
                      _d(t, 55), _d(t, 56), _d(t, 54), _d(t, 71)),
    })

    out.append({
        "id": "family_children",
        "title": "Family with two children and a yellow fever route",
        "summary": "Minor consent, a child passport that expires too soon, "
                   "and an arrival card window that has not opened yet.",
        "profile": "family_with_children",
        "brief": """[Trip]
Title: Kenya and Tanzania with the kids
Departure: %s
Return: %s

[Passports]
Name | Nationality | Passport No | Issued | Expires | DOB | Blank pages
Grace Wanjiku | KE | AK884421 | 2021-09-01 | %s | 1987-06-11 | 2
Peter Wanjiku | KE | AK884422 | 2021-09-01 | %s | 1985-02-28 | 2
Nia Wanjiku | KE | AK884423 | 2023-03-15 | %s | 2016-09-09 | 1
Tobi Wanjiku | KE | AK884424 | 2023-03-15 | %s | 2019-01-22 | 1

[Destinations]
Country | Arrive | Depart
Kenya | %s | %s
Tanzania | %s | %s

[Documents]
Insurance: 50000 EUR | %s to %s
Hotel bookings: yes
Return ticket: yes
Proof of funds: 8000 USD
Vaccination certificate: yes
Passport copy: no
"""
                   % (_d(t, 40), _d(t, 62), _d(t, 120), _d(t, 120),
                      _d(t, 70), _d(t, 70), _d(t, 41), _d(t, 55),
                      _d(t, 56), _d(t, 61), _d(t, 39), _d(t, 63)),
    })

    out.append({
        "id": "messy_brief",
        "title": "A brief written in a hurry",
        "summary": "No return date, no insurance, stale bank statements, a "
                   "missing photo and a bare one-way ticket note.",
        "profile": "general",
        "brief": """[trip]
Title: somewhere warm
Departure: %s

[passports]
Name | Nationality | Passport No | Issued | Expires
Sam Okonkwo | NG | A9988221 | 2018-04-02 | %s

[destinations]
Country | Arrive | Depart
Morocco | %s | %s

[documents]
Bank statements: %s
Photo: %s
Return ticket: no
Insurance: yes

[notes]
The flight is booked but the hotel is not.
"""
                   % (_d(t, 30), _d(t, 90), _d(t, 31), _d(t, 45),
                      _d(t, -400), _d(t, -300)),
    })

    return out


def sample_by_id(sample_id, today=None):
    for s in _samples(today):
        if s["id"] == sample_id:
            return s
    return None
