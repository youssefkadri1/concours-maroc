#!/usr/bin/env python3
"""Tests for the emploi-public browser-extraction import.

Synthetic data only; nothing is written outside temp dirs.
Run: python3 -m unittest discover -s tests -v
"""

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def load_module(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


update_jobs = load_module("update_jobs")
import_emploi = load_module("import_emploi_public")
FIXTURE = json.loads(
    (ROOT / "tests" / "fixtures" / "emploi_public_browser_sample.json")
    .read_text(encoding="utf-8"))
SEEN = "2026-12-29T13:30:00Z"


def existing_job(**overrides):
    job = update_jobs.blank_job()
    job.update({
        "id": "existing1", "slug": "existing-job",
        "title": "Concours de recrutement de Administrateur 2ème grade",
        "organization": "Ministère Exemple", "positions": 13,
        "deadline": "2027-01-13T16:30:00", "status": "active",
        "source_url": "https://mcinet.example/annonce/1",
        "official_url": "https://mcinet.example/annonce/1",
        "source_name": "mcinet.gov.ma", "history": [],
    })
    job.update(overrides)
    return job


class TestConvert(unittest.TestCase):
    def test_french_deadline_and_fields(self):
        raw, category = import_emploi.convert_item(FIXTURE["items"][0])
        self.assertEqual(raw["deadline"], "2027-01-13T16:30:00")
        self.assertEqual(raw["positions"], 13)
        self.assertEqual(raw["scale"], 11)
        self.assertIn("Administrateur 2ème grade", raw["grade"])
        self.assertEqual(category, "مصالح الدولة")
        self.assertEqual(raw["official_url"], raw["source_url"])

    def test_posts_as_text(self):
        raw, _ = import_emploi.convert_item(FIXTURE["items"][1])
        self.assertEqual(raw["positions"], 5)

    def test_non_official_url_rejected(self):
        raw, _ = import_emploi.convert_item(FIXTURE["items"][4])
        self.assertIsNone(raw["source_url"])

    def test_fabricated_uuid_rejected_to_review(self):
        # Browser extraction twice invented UUIDs: zero runs and
        # sequential hex. Both must be refused (url None -> review).
        for bad in ("31d4be77-2e4a-45c2-8d9b-000000000000",
                    "7616593d-1234-4abc-8def-0123456789ab",
                    "e5864225-0000-4000-8000-000000000000"):
            item = dict(FIXTURE["items"][0], verified_detail_url=True,
                        url=f"https://www.emploi-public.ma/fr/concours/"
                            f"details/{bad}")
            raw, _ = import_emploi.convert_item(item)
            self.assertIsNone(raw["source_url"], bad)
        doc = {"items": [dict(
            FIXTURE["items"][0], verified_detail_url=True,
            url="https://www.emploi-public.ma/fr/concours/details/"
                "31d4be77-2e4a-45c2-8d9b-000000000000")]}
        jobs, review, stats = import_emploi.import_document([], doc, SEEN)
        self.assertEqual((len(jobs), len(review), stats["review"]),
                         (0, 1, 1))

    def test_unverified_detail_url_publishes_category_list(self):
        # Spot-checks showed extracted UUIDs can open a different
        # concours: unverified items publish the category list URL with
        # a note, never the extracted detail link.
        item = dict(FIXTURE["items"][0], verified_detail_url=False)
        raw, _ = import_emploi.convert_item(item)
        self.assertEqual(
            raw["source_url"],
            "https://www.emploi-public.ma/fr/concours-liste"
            "?stat=service_etat")
        self.assertIn("غير متحقق", raw["source_note"])
        self.assertTrue(raw["identity_key"])
        # Two unverified items in one category share the list URL but
        # keep distinct identities (title+organisation+deadline).
        other = dict(FIXTURE["items"][1], verified_detail_url=False)
        jobs, _r, stats = import_emploi.import_document(
            [], {"items": [item, other]}, SEEN)
        self.assertEqual(stats["new"], 2)
        self.assertEqual(len({j["id"] for j in jobs}), 2)
        self.assertTrue(all("/details/" not in j["source_url"]
                            for j in jobs))


class TestImportDocument(unittest.TestCase):
    def test_import_dedupe_and_review(self):
        jobs, review, stats = import_emploi.import_document(
            [], copy.deepcopy(FIXTURE), SEEN)
        # 5 extracted: 2 published, 1 in-batch duplicate, 2 to review
        # (missing deadline, non-official URL).
        self.assertEqual(stats["items_found"], 5)
        self.assertEqual(stats["new"], 2)
        self.assertEqual(stats["duplicates"], 1)
        self.assertEqual(stats["review"], 2)
        self.assertEqual(len(review), 2)
        self.assertEqual(len(jobs), 2)
        self.assertTrue(all(j["source_name"] == "emploi-public.ma"
                            for j in jobs))
        self.assertTrue(all(j["status"] == "active" for j in jobs))
        self.assertEqual(stats["active"], 2)

    def test_cross_source_duplicate_dropped_existing_kept(self):
        existing = [existing_job()]
        jobs, _review, stats = import_emploi.import_document(
            existing, copy.deepcopy(FIXTURE), SEEN)
        # The Administrateur item matches the ministry-site record
        # (title/institution/deadline) -> duplicate, existing untouched.
        self.assertEqual(stats["duplicates"], 2)  # cross-source + in-batch
        kept = [j for j in jobs if j["id"] == "existing1"]
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["source_name"], "mcinet.gov.ma")

    def test_extension_on_reimport_records_history(self):
        jobs, _r, _s = import_emploi.import_document(
            [], copy.deepcopy(FIXTURE), SEEN)
        later = copy.deepcopy(FIXTURE)
        later["items"] = [dict(FIXTURE["items"][0],
                               deadline_text="20 Janvier 2027 - 16:30")]
        jobs, _r, stats = import_emploi.import_document(
            jobs, later, "2027-01-10T10:00:00Z")
        self.assertEqual(stats["updated"], 1)
        job = [j for j in jobs if j["positions"] == 13][0]
        self.assertEqual(job["deadline"], "2027-01-20T16:30:00")
        self.assertIn("deadline_changed",
                      [h["type"] for h in job["history"]])

    def test_expired_archived_not_deleted(self):
        doc = {"items": [dict(FIXTURE["items"][0],
                              deadline_text="1 Janvier 2026")]}
        jobs, _r, stats = import_emploi.import_document([], doc, SEEN)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["status"], "expired")
        self.assertEqual(stats["active"], 0)

    def test_bare_list_accepted_and_inputs_not_mutated(self):
        existing = [existing_job()]
        snapshot = copy.deepcopy(existing)
        jobs, _r, _s = import_emploi.import_document(
            existing, copy.deepcopy(FIXTURE["items"]), SEEN)
        self.assertEqual(existing, snapshot)
        self.assertGreaterEqual(len(jobs), 2)


if __name__ == "__main__":
    unittest.main()
