# visa-ready-forge

**A local-first trip visa, passport and entry-readiness workbench.**

Paste a short brief about a trip you are planning. Get back a 0-100 readiness
score, every finding with the evidence that triggered it, a dated deadline list,
a per-traveller visa and transit requirement table, and a document checklist
assembled from the visa you actually need.

No API keys. No network calls. No LLM. Your passport numbers never leave your
machine.

---

## Why this exists

Almost every "is this trip going to work" question turns into the same three
problems:

1. **The passport question.** Not "is it expired" but "is it valid long
   enough for *this* destination, given *this* rule". Schengen wants three
   months past your departure and a passport issued in the last ten years. The
   UK wants validity for the whole stay. A child passport issued for five
   years runs out years before you think it does.
2. **The visa question.** The requirement depends on the passport, the
   destination and the route. A connection in the United States is entry into
   the United States. A Brazilian passport connecting through Atlanta needs a
   US visa even if the traveller never leaves the airport.
3. **The timing question.** Consular visas take weeks plus courier time. An
   e-visa takes days. An ETA takes minutes but has to be approved before you
   board. And the arrival cards (TDAC, MDAC, SG Arrival Card, K-ETA) only open
   three days before you land.

This tool answers all three, then tells you exactly what to fix first.

## What it checks

**Passport validity** (five rules per traveller)

- expired before departure, or expiring during the trip
- the destination's own validity margin (3 months for Schengen, 6 for most of
  the world, "valid for the whole stay" for the UK)
- Schengen's ten-year issue-date rule
- blank pages, damaged documents, minors, passports issued in the future

**Visa and transit eligibility**

- the requirement for every traveller passport at every destination and every
  transit stop: visa free, travel authorisation, e-visa, visa on arrival,
  consular visa, or unknown
- transit rules that differ from the entry rules (the US, Singapore, the UK,
  Schengen, Japan, Canada)
- stay length against the visa-free allowance
- mixed nationalities in one group, and the rolling 180-day window

**Timing and processing**

- the apply-by date for every visa, counted back from the departure date using
  the destination's processing range, courier time and a safety buffer
- whether that window has already closed
- arrival card windows, including the three-day forms that cannot be filed early

**Documents and money**

- travel insurance, including the EUR 30,000 Schengen minimum and
  non-euro policies
- stale bank statements and stale passport photos
- missing supporting documents (accommodation, return ticket, employment
  letter, invitation)
- name mismatches between the passport and the booking
- proof of funds where the destination asks for it

**Entry and health**

- yellow fever certificates on routes that touch an endemic country,
  including the ten-day rule after the first dose
- polio certificates
- visa-on-arrival cash, proof of funds, onward tickets and accommodation

## Install and run

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python3 run.py

Then open http://127.0.0.1:5003

Python 3.9 or newer. The only dependency is Flask.

## The brief format

Plain text, bracketed sections. Everything is optional except the parts that
matter, and the parser is forgiving about capitalisation, header rows and date
formats.

    [Trip]
    Title: Spring in Japan and Singapore
    Purpose: tourism
    Departure: 2026-04-10
    Return: 2026-04-24

    [Passports]
    Name | Nationality | Passport No | Issued | Expires | DOB | Blank pages | Condition
    Alex Morgan | US | 512044871 | 2021-06-02 | 2031-06-01 | 1990-04-12 | 3 | good

    [Destinations]
    Country | Arrive | Depart | Purpose
    Japan | 2026-04-11 | 2026-04-20 | tourism
    Singapore | 2026-04-21 | 2026-04-23 | tourism

    [Transit]
    Country | Arrive | Depart
    United States | 2026-04-10 | 2026-04-11

    [Documents]
    Passport copy: yes
    Photo: 2026-03-15
    Bank statements: 2026-02-01
    Insurance: 40000 EUR | 2026-04-09 to 2026-04-25
    Hotel bookings: yes
    Return ticket: yes
    Employment letter: yes
    Vaccination certificate: yes

Dates can be written as 2026-04-10, 04/10/2026, 10.04.2026, 10 April 2026 or
April 10, 2026.

Document lines take the form "name: value", and the value can carry extra
pipe-separated cells, such as an insurance amount, a currency and a date range.

## Scoring

Five axes, weighted by the profile you pick:

| Axis | What it measures |
| --- | --- |
| Passport validity | will the passport let them travel |
| Visa and transit eligibility | do they have the right permission to enter |
| Timing and processing | will the paperwork arrive in time |
| Documents and money | will the supporting file be accepted |
| Entry and health | what the border and the airline will ask for |

Six profiles re-weight the axes: general, family with children, business
travel, transit heavy routing, remote or expedition travel, and first time
travelling this route.

Structural caps stop a brief from scoring well by skipping the hard part. An
expired passport caps the review at 40 no matter how tidy the rest of the
file is. A visa whose application window has closed caps it at 45. Insurance
under the Schengen minimum caps it at 55.

Verdict bands: 90 ready to travel, 75 almost there, 60 needs attention, 40 at
risk, below 40 do not travel on this file.

## Command line

    python3 -m visa_ready.cli brief.txt                 # readable summary
    python3 -m visa_ready.cli brief.txt --format markdown
    python3 -m visa_ready.cli brief.txt --format json
    python3 -m visa_ready.cli brief.txt --format csv
    python3 -m visa_ready.cli brief.txt --format ics     # deadline calendar
    python3 -m visa_ready.cli brief.txt --profile business_travel
    python3 -m visa_ready.cli --samples
    python3 -m visa_ready.cli --sample ready_japan

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /api/analyze | analyse a brief, returns the full result |
| GET | /api/samples | list the built-in sample briefs |
| GET | /api/samples/<id> | fetch one sample brief |
| GET | /api/profiles | list the scoring profiles and their weights |
| POST | /api/export/<fmt> | markdown, json, csv or ics |
| GET | /api/runs | the saved run log |
| POST | /api/runs | save a run |
| GET | /api/runs/<id> | fetch a saved run |
| PATCH | /api/runs/<id> | set a rating and notes |
| DELETE | /api/runs/<id> | delete a run |

## Built-in samples

Load them from the sample picker in the UI, or print them with the CLI.

| Sample | What it shows |
| --- | --- |
| ready_japan | the control case: two visa-free destinations, everything in order |
| expired_passport | a passport that runs out mid-trip |
| tight_visa_window | a Schengen visa with no time left to apply |
| transit_usa | a US connection that counts as entry |
| family_children | minors, a short child passport and a yellow fever route |
| messy_brief | a brief written in a hurry, half of it missing |

## Built-in sample scores

    ready_japan         98  ready_to_travel
    expired_passport    40  at_risk
    tight_visa_window   45  at_risk
    transit_usa         45  at_risk
    family_children     45  at_risk
    messy_brief         45  at_risk

## Tests

    python3 -m unittest discover -s tests

50 tests covering the parser, the rules, the scoring, the API, the exports and
the contract between the frontend and the backend.

## Limits, honestly

- **This is not legal advice and not an official source.** The country data is
  a planning snapshot (December 2026) covering about thirty destinations and
  twenty-five passports. Visa policy changes constantly. Confirm every
  requirement on the official embassy or immigration site before you book
  anything non-refundable.
- Where the data does not decide a combination, the tool says so
  ("requirement unknown, verify by hand") rather than guessing. That is
  deliberate.
- The tool checks the paperwork, not the person. Character tests, prior
  refusals, overstays in the group's history and the judgement of a consular
  officer are outside what any checklist can reach.
- Passport numbers, dates of birth and medical details are sensitive. Keep
  the brief local, and do not paste it into a chat window.

## Stack

Flask, SQLite, vanilla JavaScript. Standard library analysis engine: the
brief parser, the date handling, the country and visa data, the rules, the
scoring and the exports are all written from scratch in plain Python with no
third-party libraries and no network access.

## License

MIT.
