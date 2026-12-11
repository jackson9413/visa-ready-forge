"""API and frontend contract tests for visa-ready-forge."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["VISA_READY_DB"] = os.path.join(tempfile.gettempdir(),
                                           "visa_ready_test.db")

from visa_ready.app import app
from visa_ready.samples import _samples

BRIEF = """[Trip]
Title: API test trip
Departure: 2026-11-01
Return: 2026-11-10

[Passports]
Name | Nationality | Passport No | Issued | Expires
Test Person | US | 123456789 | 2016-01-01 | 2030-01-01

[Destinations]
Country | Arrive | Depart
Japan | 2026-11-02 | 2026-11-09
"""


class ApiTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")

    def test_index_served(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        body = res.get_data(as_text=True)
        self.assertIn("visa-ready-forge", body)

    def test_analyze_returns_full_result(self):
        res = self.client.post("/api/analyze", json={"brief": BRIEF})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        for key in ("score", "verdict", "axis_scores", "findings",
                    "requirements", "deadlines", "checklist", "fix_plan"):
            self.assertIn(key, data)
        self.assertIsInstance(data["score"], int)
        self.assertTrue(data["requirements"])

    def test_analyze_rejects_empty_brief(self):
        res = self.client.post("/api/analyze", json={"brief": ""})
        self.assertEqual(res.status_code, 400)

    def test_samples_endpoint(self):
        res = self.client.get("/api/samples")
        self.assertEqual(res.status_code, 200)
        samples = res.get_json()["samples"]
        self.assertGreaterEqual(len(samples), 5)
        for s in samples:
            self.assertIn("id", s)
            self.assertIn("title", s)

    def test_sample_by_id(self):
        res = self.client.get("/api/samples/ready_japan")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("[Trip]", data["brief"])

    def test_missing_sample(self):
        res = self.client.get("/api/samples/nope")
        self.assertEqual(res.status_code, 404)

    def test_profiles_endpoint(self):
        res = self.client.get("/api/profiles")
        self.assertEqual(res.status_code, 200)
        profiles = res.get_json()["profiles"]
        self.assertGreaterEqual(len(profiles), 4)
        for p in profiles:
            self.assertIn("weights", p)

    def test_exports(self):
        for fmt, needle in (("json", '"score"'), ("markdown", "# "),
                            ("csv", "kind,traveller"), ("ics", "BEGIN:VCALENDAR")):
            res = self.client.post("/api/export/" + fmt, json={"brief": BRIEF})
            self.assertEqual(res.status_code, 200, fmt)
            self.assertIn(needle, res.get_data(as_text=True))

    def test_unknown_export_format(self):
        res = self.client.post("/api/export/pdf", json={"brief": BRIEF})
        self.assertEqual(res.status_code, 404)

    def test_run_crud(self):
        res = self.client.post("/api/runs", json={"brief": BRIEF,
                                                   "title": "Saved trip"})
        self.assertEqual(res.status_code, 200)
        run_id = res.get_json()["id"]

        res = self.client.get("/api/runs")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.get_json()["runs"])

        res = self.client.get("/api/runs/%d" % run_id)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["title"], "Saved trip")

        res = self.client.patch("/api/runs/%d" % run_id,
                                json={"rating": 4, "notes": "looked good"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["rating"], 4)

        res = self.client.delete("/api/runs/%d" % run_id)
        self.assertEqual(res.status_code, 200)
        res = self.client.get("/api/runs/%d" % run_id)
        self.assertEqual(res.status_code, 404)


class FrontendContractTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_static_files_exist(self):
        for path in ("/static/app.js", "/static/styles.css"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, path)

    def test_frontend_uses_the_api_fields(self):
        res = self.client.get("/static/app.js")
        body = res.get_data(as_text=True)
        for field in ("score", "verdict_label", "verdict_advice",
                      "axis_scores", "axis_labels", "counts", "findings",
                      "fix_plan", "requirements", "deadlines", "checklist"):
            self.assertIn(field, body, field)

    def test_frontend_endpoints_exist(self):
        body = self.client.get("/static/app.js").get_data(as_text=True)
        for endpoint in ("/api/analyze", "/api/samples", "/api/profiles",
                         "/api/export/"):
            self.assertIn(endpoint, body, endpoint)

    def test_html_has_the_panels(self):
        body = self.client.get("/").get_data(as_text=True)
        for marker in ("id=\"brief\"", "id=\"score\"", "id=\"axes\"",
                       "id=\"tab-findings\"", "id=\"tab-checklist\""):
            self.assertIn(marker, body, marker)


if __name__ == "__main__":
    unittest.main(verbosity=2)
