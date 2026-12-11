"""Engine tests for visa-ready-forge."""

import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from visa_ready.engine import analyse
from visa_ready.parser import parse_date
from visa_ready.rules import normalise_nationality, resolve_country
from visa_ready.samples import _samples

TODAY = date(2026, 6, 1)


def brief(body):
    return body


def finding_ids(result):
    return [f["id"] for f in result["findings"]]


class ParserTests(unittest.TestCase):

    def test_date_formats(self):
        self.assertEqual(parse_date("2026-03-10"), date(2026, 3, 10))
        self.assertEqual(parse_date("03/10/2026"), date(2026, 3, 10))
        self.assertEqual(parse_date("10.03.2026"), date(2026, 3, 10))
        self.assertEqual(parse_date("10 March 2026"), date(2026, 3, 10))
        self.assertEqual(parse_date("March 10, 2026"), date(2026, 3, 10))
        self.assertEqual(parse_date("March 2026"), date(2026, 3, 1))
        self.assertIsNone(parse_date("not a date"))
        self.assertIsNone(parse_date(""))

    def test_country_resolution(self):
        self.assertEqual(resolve_country("Japan"), "japan")
        self.assertEqual(resolve_country("united states"), "usa")
        self.assertEqual(resolve_country("Germany"), "germany")
        self.assertEqual(resolve_country("Holland"), "netherlands")
        self.assertIsNone(resolve_country("Atlantis"))

    def test_nationality_normalisation(self):
        self.assertEqual(normalise_nationality("US"), "US")
        self.assertEqual(normalise_nationality("United States"), "US")
        self.assertEqual(normalise_nationality("british"), "GB")
        self.assertEqual(normalise_nationality("Nowhere"), None)


class SampleTests(unittest.TestCase):

    def test_all_samples_parse(self):
        for sample in _samples(TODAY):
            result = analyse(sample["brief"], today=TODAY,
                             profile=sample["profile"])
            self.assertIsInstance(result["score"], int)
            self.assertIn(result["verdict"], [
                "ready_to_travel", "almost_there", "needs_attention",
                "at_risk", "do_not_travel"])
            self.assertGreaterEqual(result["score"], 0)
            self.assertLessEqual(result["score"], 100)

    def test_control_case_scores_high(self):
        sample = next(s for s in _samples(TODAY) if s["id"] == "ready_japan")
        result = analyse(sample["brief"], today=TODAY)
        self.assertGreaterEqual(result["score"], 75)
        self.assertNotIn("passport_expired_before_departure",
                         finding_ids(result))
        self.assertNotIn("visa_required_not_held", finding_ids(result))

    def test_broken_cases_score_lower(self):
        broken = ["expired_passport", "tight_visa_window", "transit_usa"]
        for sample_id in broken:
            sample = next(s for s in _samples(TODAY) if s["id"] == sample_id)
            result = analyse(sample["brief"], today=TODAY)
            self.assertLess(result["score"], 75, sample_id)


class PassportTests(unittest.TestCase):

    def test_expired_passport_is_critical(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-10

[Passports]
Name | Nationality | Passport No | Issued | Expires
A Person | US | X1 | 2015-01-01 | 2026-07-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-08-02 | 2026-08-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("passport_expired_before_departure", finding_ids(result))
        self.assertLessEqual(result["score"], 40)

    def test_passport_expiring_mid_trip(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-20

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2026-08-10

[Destinations]
Country | Arrive | Depart
Japan | 2026-08-02 | 2026-08-19
"""
        result = analyse(text, today=TODAY)
        self.assertIn("passport_expires_during_trip", finding_ids(result))

    def test_schengen_validity_margin(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-20

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2026-09-15

[Destinations]
Country | Arrive | Depart
Germany | 2026-08-02 | 2026-08-19
"""
        result = analyse(text, today=TODAY)
        self.assertIn("passport_validity_insufficient", finding_ids(result))

    def test_schengen_ten_year_issue_rule(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-10

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2010-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-08-02 | 2026-08-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("passport_issued_over_10_years", finding_ids(result))

    def test_blank_pages(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-10

[Passports]
Name | Nationality | Issued | Expires | Blank pages
A Person | IN | 2016-01-01 | 2030-01-01 | 1

[Destinations]
Country | Arrive | Depart
Germany | 2026-08-02 | 2026-08-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("insufficient_blank_pages", finding_ids(result))

    def test_missing_expiry_is_critical(self):
        text = """[Trip]
Departure: 2026-08-01

[Passports]
Name | Nationality | Passport No
A Person | US | X1

[Destinations]
Country | Arrive | Depart
Japan | 2026-08-02 | 2026-08-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("missing_expiry", finding_ids(result))

    def test_child_traveller_flagged(self):
        text = """[Trip]
Departure: 2026-08-01
Return: 2026-08-10

[Passports]
Name | Nationality | Issued | Expires | DOB
Kid | US | 2023-01-01 | 2028-01-01 | 2018-05-05

[Destinations]
Country | Arrive | Depart
Japan | 2026-08-02 | 2026-08-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("child_traveller", finding_ids(result))


class VisaTests(unittest.TestCase):

    def test_visa_required_for_india_to_schengen(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-11-02 | 2026-11-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("visa_required_not_held", finding_ids(result))
        self.assertLessEqual(result["score"], 45)

    def test_visa_free_for_us_to_japan(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-11-02 | 2026-11-09
"""
        result = analyse(text, today=TODAY)
        self.assertNotIn("visa_required_not_held", finding_ids(result))
        reqs = result["requirements"]
        self.assertEqual(reqs[0]["requirement"], "visa_free")

    def test_transit_through_usa_requires_visa_for_brazil(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | BR | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-11-02 | 2026-11-09

[Transit]
Country | Arrive | Depart
United States | 2026-11-01 | 2026-11-02
"""
        result = analyse(text, today=TODAY)
        self.assertIn("transit_visa_required", finding_ids(result))

    def test_transit_through_usa_visa_waiver_needs_esta(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | DE | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-11-02 | 2026-11-09

[Transit]
Country | Arrive | Depart
United States | 2026-11-01 | 2026-11-02
"""
        result = analyse(text, today=TODAY)
        self.assertIn("transit_authorisation_required", finding_ids(result))

    def test_unknown_requirement_is_flagged(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | BR | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
South Africa | 2026-11-02 | 2026-11-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("requirement_unknown", finding_ids(result))

    def test_stay_longer_than_visa_free_allowance(self):
        text = """[Trip]
Departure: 2026-01-01
Return: 2026-12-31

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-01-02 | 2026-12-30
"""
        result = analyse(text, today=TODAY)
        self.assertIn("stay_exceeds_allowance", finding_ids(result))

    def test_mixed_nationalities_flagged(self):
        text = """[Trip]
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01
B Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-11-02 | 2026-11-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("mixed_nationalities", finding_ids(result))


class TimingTests(unittest.TestCase):

    def test_visa_window_closed_when_departure_is_too_close(self):
        text = """[Trip]
Departure: 2026-06-10
Return: 2026-06-20

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-06-11 | 2026-06-19
"""
        result = analyse(text, today=TODAY)
        self.assertIn("visa_window_closed", finding_ids(result))
        self.assertLessEqual(result["score"], 45)

    def test_deadline_is_generated(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09
"""
        result = analyse(text, today=TODAY)
        self.assertTrue(result["deadlines"])
        kinds = set(d["kind"] for d in result["deadlines"])
        self.assertIn("visa", kinds)

    def test_departure_in_the_past(self):
        text = """[Trip]
Departure: 2026-01-01
Return: 2026-01-10

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-01-02 | 2026-01-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("departure_in_past", finding_ids(result))

    def test_arrival_card_window_not_open_yet(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Thailand | 2026-12-02 | 2026-12-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("arrival_card_not_open_yet", finding_ids(result))

    def test_no_departure_date_is_critical(self):
        text = """[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01
"""
        result = analyse(text, today=TODAY)
        self.assertIn("no_departure_date", finding_ids(result))
        self.assertLessEqual(result["score"], 40)


class DocumentTests(unittest.TestCase):

    def test_missing_insurance(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("no_insurance", finding_ids(result))

    def test_insurance_below_schengen_minimum(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09

[Documents]
Insurance: 10000 EUR
"""
        result = analyse(text, today=TODAY)
        self.assertIn("insurance_cover_too_low", finding_ids(result))
        self.assertLessEqual(result["score"], 55)

    def test_stale_bank_statements(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09

[Documents]
Bank statements: 2025-01-10
"""
        result = analyse(text, today=TODAY)
        self.assertIn("bank_statements_old", finding_ids(result))

    def test_name_mismatch(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
Alex Morgan | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-12-02 | 2026-12-09

[Documents]
Booking name: J Smith
"""
        result = analyse(text, today=TODAY)
        self.assertIn("name_mismatch", finding_ids(result))

    def test_missing_support_documents_for_visa(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09
"""
        result = analyse(text, today=TODAY)
        self.assertIn("missing_support_doc", finding_ids(result))

    def test_checklist_is_populated(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09
"""
        result = analyse(text, today=TODAY)
        self.assertTrue(result["checklist"])
        flat = [i["item"] for s in result["checklist"] for i in s["items"]]
        self.assertTrue(any("visa" in i.lower() for i in flat))
        self.assertTrue(any("insurance" in i.lower() for i in flat))


class HealthTests(unittest.TestCase):

    def test_yellow_fever_missing_on_endemic_route(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-20

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Kenya | 2026-12-02 | 2026-12-09
India | 2026-12-10 | 2026-12-19
"""
        result = analyse(text, today=TODAY)
        self.assertIn("yellow_fever_missing", finding_ids(result))
        self.assertLessEqual(result["score"], 50)

    def test_yellow_fever_certificate_too_recent(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-20

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Kenya | 2026-12-02 | 2026-12-09
India | 2026-12-10 | 2026-12-19

[Documents]
Vaccination certificate: 2026-11-28
"""
        result = analyse(text, today=TODAY)
        self.assertIn("yellow_fever_too_soon", finding_ids(result))

    def test_polio_flag_on_pakistan_route(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-20

[Passports]
Name | Nationality | Issued | Expires
A Person | US | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Pakistan | 2026-12-02 | 2026-12-19
"""
        result = analyse(text, today=TODAY)
        self.assertIn("polio_certificate", finding_ids(result))


class ProfileTests(unittest.TestCase):

    def test_profiles_change_the_weights(self):
        text = """[Trip]
Departure: 2026-12-01
Return: 2026-12-10

[Passports]
Name | Nationality | Issued | Expires
A Person | IN | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Germany | 2026-12-02 | 2026-12-09
"""
        general = analyse(text, today=TODAY, profile="general")
        business = analyse(text, today=TODAY, profile="business_travel")
        self.assertNotEqual(general["axis_weights"], business["axis_weights"])
        self.assertEqual(business["profile"], "business_travel")


if __name__ == "__main__":
    unittest.main(verbosity=2)
