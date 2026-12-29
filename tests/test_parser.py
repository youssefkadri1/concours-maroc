#!/usr/bin/env python3
"""Stdlib unittest suite: parser, merging/history, page generation.
Run: python3 -m unittest discover -s tests -v   (from repo root)
All data here is synthetic and written only to temp directories."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


update_jobs = load_module("update_jobs")
generate_pages = load_module("generate_pages")
FIXTURE = (ROOT / "tests" / "fixtures" / "emploi_public_sample.html").read_text(
    encoding="utf-8")
META = {"source_name": "emploi-public.ma", "sector": "القطاع العام",
        "category": "مصالح الدولة"}


class TestDatesAndSlug(unittest.TestCase):
    def test_french_dates(self):
        self.assertEqual(update_jobs.parse_date("12 janvier 2027 - 16:30"),
                         "2027-01-12T16:30:00")
        self.assertEqual(update_jobs.parse_date("8 février 2027"), "2027-02-08")
        self.assertEqual(update_jobs.parse_date("1 août 2027"), "2027-08-01")
        self.assertEqual(update_jobs.parse_date("31/12/2026"), "2026-12-31")
        self.assertIsNone(update_jobs.parse_date("aucune date"))

    def test_arabic_and_numeric_dates(self):
        self.assertEqual(update_jobs.parse_date("02 دجنبر 2026"), "2026-12-02")
        self.assertEqual(update_jobs.parse_date("13 نونبر 2026"), "2026-11-13")
        self.assertEqual(update_jobs.parse_date("28-12-2026"), "2026-12-28")

    def test_slug(self):
        self.assertEqual(update_jobs.slugify("Concours de Techniciens!"),
                         "concours-de-techniciens")
        self.assertTrue(update_jobs.slugify("مباراة توظيف").startswith("concours"))
        self.assertNotEqual(update_jobs.slugify("Concours X", "abcdef123"),
                            update_jobs.slugify("Concours X", "999999999"))


class TestParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = update_jobs.parse_listing(FIXTURE, "https://www.emploi-public.ma")
        cls.by_url = {i["source_url"]: i for i in cls.items}

    def test_finds_cards_and_dedupes(self):
        # 4 cards; the duplicate detail link in card 2 must not double-count,
        # and the pagination link must be ignored.
        self.assertEqual(len(self.items), 4)

    def test_first_card_fields(self):
        item = self.by_url["https://www.emploi-public.ma/fr/concours/detail/12345"]
        self.assertEqual(item["title"],
                         "Concours de recrutement de techniciens de 3ème grade")
        self.assertEqual(item["organization"], "Ministère de l'Équipement et de l'Eau")
        self.assertEqual(item["positions"], 25)
        self.assertEqual(item["scale"], 9)
        self.assertEqual(item["deadline"], "2027-01-12T16:30:00")
        self.assertEqual(item["exam_date"], "2027-02-08")
        self.assertEqual(item["pdf_url"],
                         "https://www.emploi-public.ma/files/avis-12345.pdf")
        self.assertFalse(item["cancelled"])

    def test_title_from_link_text_and_singular_poste(self):
        item = self.by_url["https://www.emploi-public.ma/fr/concours/detail/12346"]
        self.assertIn("administrateurs", item["title"])
        self.assertEqual(item["positions"], 1)
        self.assertEqual(item["deadline"], "2026-12-20T23:59:00")

    def test_cancellation_detected(self):
        item = self.by_url["https://www.emploi-public.ma/fr/concours/detail/12347"]
        self.assertTrue(item["cancelled"])

    def test_incomplete_goes_to_review_not_published(self):
        jobs, review, stats = update_jobs.merge_jobs(
            [], self.items, META, "2026-12-29T10:00:00Z")
        titles = [j["title"] for j in jobs]
        self.assertNotIn("Annonce sans date limite (incomplète)", titles)
        self.assertEqual(len(review), 1)
        self.assertIn("deadline", review[0]["reason"])
        # Card 2 deadline (2026-12-20) already passed at merge time -> expired.
        by_title = {j["title"]: j for j in jobs}
        expired = [j for j in jobs if j["status"] == "expired"]
        cancelled = [j for j in jobs if j["status"] == "cancelled"]
        active = [j for j in jobs if j["status"] == "active"]
        self.assertEqual((len(active), len(expired), len(cancelled)), (1, 1, 1))
        self.assertTrue(all(j["slug"] for j in jobs))
        self.assertEqual(len({j["slug"] for j in jobs}), len(jobs))
        _ = by_title


class TestMergeHistory(unittest.TestCase):
    def _raw(self, deadline, cancelled=False, positions=5):
        return {"title": "Concours Test", "organization": "Org Test",
                "positions": positions, "deadline": deadline,
                "exam_date": None, "published_at": None, "grade": None,
                "scale": None, "city": None, "region": None,
                "cancelled": cancelled,
                "source_url": "https://www.emploi-public.ma/fr/concours/detail/999",
                "official_url": "https://www.emploi-public.ma/fr/concours/detail/999",
                "pdf_url": None}

    def test_deadline_extension_and_cancellation_history(self):
        jobs, _, _ = update_jobs.merge_jobs(
            [], [self._raw("2027-01-10")], META, "2026-12-29T10:00:00Z")
        self.assertEqual(jobs[0]["status"], "active")
        first_slug = jobs[0]["slug"]

        # Deadline extended: same job, slug stable, history recorded.
        jobs, _, _ = update_jobs.merge_jobs(
            jobs, [self._raw("2027-01-25")], META, "2027-01-05T10:00:00Z")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["slug"], first_slug)
        types = [h["type"] for h in jobs[0]["history"]]
        self.assertIn("deadline_changed", types)
        change = [h for h in jobs[0]["history"] if h["type"] == "deadline_changed"][0]
        self.assertEqual((change["old"], change["new"]), ("2027-01-10", "2027-01-25"))

        # Then cancelled.
        jobs, _, _ = update_jobs.merge_jobs(
            jobs, [self._raw("2027-01-25", cancelled=True)], META,
            "2027-01-06T10:00:00Z")
        self.assertEqual(jobs[0]["status"], "cancelled")
        self.assertIn("cancelled", [h["type"] for h in jobs[0]["history"]])

    def test_expiry_without_deletion(self):
        jobs, _, _ = update_jobs.merge_jobs(
            [], [self._raw("2027-01-10")], META, "2026-12-29T10:00:00Z")
        jobs, _, _ = update_jobs.merge_jobs(jobs, [], META, "2027-02-01T10:00:00Z")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["status"], "expired")


class TestGeneratePages(unittest.TestCase):
    def _job(self, slug, status, deadline, title="Concours <script>alert(1)</script>"):
        job = update_jobs.blank_job()
        job.update({"id": slug, "slug": slug, "title": title,
                    "organization": "Org & Fils", "positions": 3,
                    "deadline": deadline, "status": status,
                    "official_url": "https://example.ma/annonce",
                    "source_url": "https://example.ma/annonce",
                    "source_name": "example.ma",
                    "first_seen_at": "2026-12-29T10:00:00Z",
                    "last_verified_at": "2026-12-29T10:00:00Z"})
        return job

    def test_jobposting_only_for_active_and_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            jobs = [self._job("active-job", "active", "2027-06-01T16:30:00"),
                    self._job("expired-job", "expired", "2026-01-01"),
                    self._job("cancelled-job", "cancelled", "2027-06-01")]
            jobs_path = tmp / "jobs.json"
            jobs_path.write_text(json.dumps(
                {"updated_at": "2026-12-29T10:00:00Z", "jobs": jobs}),
                encoding="utf-8")
            out = tmp / "public"
            result = generate_pages.generate(jobs_path, out, today="2026-12-29")
            self.assertEqual(result["pages"], 3)

            active = (out / "concours/active-job/index.html").read_text(encoding="utf-8")
            expired = (out / "concours/expired-job/index.html").read_text(encoding="utf-8")
            cancelled = (out / "concours/cancelled-job/index.html").read_text(
                encoding="utf-8")
            self.assertIn('"@type": "JobPosting"', active)
            self.assertNotIn("JobPosting", expired)
            self.assertNotIn("JobPosting", cancelled)
            self.assertIn("BreadcrumbList", active)
            self.assertIn("cm_favorites", active)
            # HTML escaping: raw script tag from the title must not appear.
            self.assertNotIn("<script>alert(1)</script>", active)
            self.assertIn("&lt;script&gt;", active)
            self.assertIn("Org &amp; Fils", active)

            sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("/concours/active-job/", sitemap)
            self.assertIn("/academy/", sitemap)
            robots = (out / "robots.txt").read_text(encoding="utf-8")
            self.assertIn("Sitemap: https://wadifa.pages.dev/sitemap.xml",
                          robots)

            # Stale slug cleanup, confined to concours/.
            jobs_path.write_text(json.dumps({"jobs": jobs[:1]}), encoding="utf-8")
            result = generate_pages.generate(jobs_path, out, today="2026-12-29")
            self.assertEqual(sorted(result["removed_stale"]),
                             ["cancelled-job", "expired-job"])
            self.assertFalse((out / "concours/expired-job").exists())
            self.assertTrue((out / "concours/active-job/index.html").exists())

    def test_empty_jobs_generates_clean_sitemap(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            jobs_path = tmp / "jobs.json"
            jobs_path.write_text('{"updated_at": null, "jobs": []}', encoding="utf-8")
            out = tmp / "public"
            result = generate_pages.generate(jobs_path, out)
            self.assertEqual(result["pages"], 0)
            self.assertNotIn("/concours/", (out / "sitemap.xml").read_text(
                encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


class TestJusticeParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = (ROOT / "tests" / "fixtures" / "justice_drh_sample.html").read_text(
            encoding="utf-8")
        cls.items = update_jobs.parse_justice_listing(
            fixture, "https://drh.justice.gov.ma")

    def test_only_real_concours_extracted(self):
        # Candidate-list post and responsibility-post call are ignored;
        # the multi-concours post yields one item per sub-concours.
        self.assertEqual(len(self.items), 2)
        titles = [i["title"] for i in self.items]
        self.assertTrue(any("منتدبين قضائيين من الدرجة الثانية" in t for t in titles))
        self.assertTrue(any("محررين قضائيين من الدرجة الرابعة" in t for t in titles))

    def test_justice_fields(self):
        item = self.items[0]
        self.assertEqual(item["organization"], "وزارة العدل")
        self.assertEqual(item["deadline"], "2026-12-02")
        self.assertEqual(item["published_at"], "2026-11-13")
        self.assertTrue(item["pdf_url"].endswith("cnc_arrt51.pdf"))
        self.assertTrue(item["official_url"].endswith("/annonces/annonce-9002.aspx"))
        self.assertTrue(update_jobs.is_publishable(item))


class TestAnefParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = (ROOT / "tests" / "fixtures" / "anef_sample.json").read_text(
            encoding="utf-8")
        cls.items = update_jobs.parse_anef_json(fixture, "https://anef.gov.ma")

    def test_dedupes_and_fields(self):
        # 4 records, one exact duplicate annonce link -> 3 items.
        self.assertEqual(len(self.items), 3)
        item = self.items[0]
        self.assertEqual(item["positions"], 30)
        self.assertEqual(item["scale"], 9)
        self.assertEqual(item["grade"], "Technicien de 3ème grade")
        self.assertEqual(item["deadline"], "2027-01-05")
        self.assertIsNone(item["exam_date"])  # "Non communiquée" stays None
        self.assertEqual(item["official_url"], "https://anef.gov.ma/concours")
        self.assertIn("/download/arrete/", item["pdf_url"])
        self.assertTrue(update_jobs.is_publishable(item))

    def test_expired_and_missing_deadline(self):
        expired = self.items[1]
        self.assertEqual(expired["positions"], 1)
        self.assertEqual(expired["exam_date"], "2025-12-13")
        jobs, review, _ = update_jobs.merge_jobs(
            [], self.items,
            {"source_name": "anef.gov.ma", "sector": "القطاع العام",
             "category": "المياه والغابات"},
            "2026-12-29T10:00:00Z")
        statuses = sorted(j["status"] for j in jobs)
        self.assertEqual(statuses, ["active", "expired"])
        # Record without a deadline is unpublished review, never guessed.
        self.assertEqual(len(review), 1)
        self.assertIn("deadline", review[0]["reason"])

    def test_bad_json_is_empty_not_crash(self):
        self.assertEqual(update_jobs.parse_anef_json("<html>nope", "https://anef.gov.ma"), [])


class TestOfpptParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = (ROOT / "tests" / "fixtures" / "ofppt_sample.html").read_text(
            encoding="utf-8")
        cls.items = update_jobs.parse_ofppt_listing(
            fixture, "https://recrutement.ofppt.ma")

    def test_cards_dedupe_and_deadlines(self):
        self.assertEqual(len(self.items), 3)
        first = self.items[0]
        self.assertEqual(first["title"], "Cadre Juriste")
        self.assertEqual(first["deadline"], "2027-01-13")
        self.assertIsNone(first["positions"])  # not stated in listing
        self.assertTrue(first["source_url"].endswith("/offre/3908"))
        self.assertTrue(update_jobs.is_publishable(first))
        # "(Expirée)" suffix is stripped from the title.
        self.assertEqual(self.items[1]["title"], "Gestionnaire de Projet")
        self.assertEqual(self.items[1]["deadline"], "2026-12-28")
        # No expiration date -> unpublished review, never guessed.
        self.assertIsNone(self.items[2]["deadline"])
        self.assertFalse(update_jobs.is_publishable(self.items[2]))


class TestAbhshodParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = (ROOT / "tests" / "fixtures" / "abhshod_sample.html").read_text(
            encoding="utf-8")
        cls.items = update_jobs.parse_abhshod_listing(
            fixture, "https://abhshod.ma")

    def test_open_card_extracted_result_card_skipped(self):
        self.assertEqual(len(self.items), 1)
        item = self.items[0]
        self.assertIn("Technicien de 3ème grade", item["title"])
        self.assertEqual(item["deadline"], "2027-01-20")
        self.assertEqual(item["exam_date"], "2027-02-07")
        self.assertEqual(item["positions"], 3)
        self.assertEqual(item["scale"], 9)
        self.assertIn("/concours/details/", item["source_url"])
        self.assertTrue(update_jobs.is_publishable(item))


class TestRound2Sources(unittest.TestCase):
    """Round-2 official sources (verified live 2026-12-29)."""

    def fixture(self, name):
        return (ROOT / "tests" / "fixtures" / name).read_text(encoding="utf-8")

    def test_aukh_json_skips_responsibility(self):
        items = update_jobs.parse_aukh_json(
            self.fixture("aukh_sample.json"), "https://aukh.gov.ma")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["deadline"], "2027-01-04")
        self.assertEqual(items[0]["positions"], 1)
        self.assertTrue(items[0]["pdf_url"].endswith("avis.pdf"))

    def test_anp_json_structured_deadline(self):
        items = update_jobs.parse_anp_json(
            self.fixture("anp_sample.json"), "https://www.anp.org.ma")
        self.assertEqual(len(items), 1)  # Chef de Service skipped
        self.assertEqual(items[0]["deadline"], "2026-12-31T00:00:00")
        self.assertIn("annonce=anp-1249", items[0]["source_url"])

    def test_etalent_adm(self):
        items = update_jobs.parse_etalent_listing(
            self.fixture("adm_sample.html"), "https://adm.etalent.ma", "ADM")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["deadline"], "2027-01-12")

    def test_abht_table(self):
        items = update_jobs.parse_abht_listing(
            self.fixture("abht_sample.html"), "https://abht.ma")
        self.assertEqual(len(items), 1)  # Chefs de service skipped
        self.assertEqual(items[0]["deadline"], "2025-11-24")
        self.assertEqual(items[0]["positions"], 1)

    def test_auc_ignores_oral_table(self):
        items = update_jobs.parse_auc_listing(
            self.fixture("auc_sample.html"), "https://www.auc.ma")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["deadline"], "2026-09-14")
        self.assertEqual(items[0]["positions"], 3)

    def test_haouz_cards_deduped(self):
        items = update_jobs.parse_haouz_listing(
            self.fixture("haouz_sample.html"), "https://ormva-haouz.ma")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["deadline"], "2026-05-26")
        self.assertEqual(items[0]["positions"], 21)
        self.assertEqual(items[0]["scale"], 9)

    def test_detail_page_enrichment(self):
        item = {"title": "slug title", "source_url": "https://x.ma/a",
                "deadline": None, "positions": None, "pdf_url": None}
        out = update_jobs.parse_detail_page(
            "alomrane", self.fixture("detail_sample.html"), dict(item))
        self.assertEqual(out["deadline"], "2026-12-29")
        self.assertEqual(out["positions"], 1)
        self.assertTrue(out["title"].startswith("AVIS DE RECRUTEMENT"))

    def test_detail_listings_filter(self):
        ammc = update_jobs.parse_ammc_listing(
            '<a href="/fr/carrieres/appel-candidature-analyste">Analyste</a>'
            '<a href="/fr/carrieres/appel-candidature-interne-chef">'
            'Appel interne Chef de Service</a>',
            "https://www.ammc.ma")
        self.assertEqual(len(ammc), 1)
        self.assertIn("_detail_url", ammc[0])
        bam = update_jobs.parse_bam_listing(
            '<a href="JobDetails.aspx?id=1600&site=11">CHARGÉS (H/F)</a>',
            "https://bkam.csod.com/ats/careersite/")
        self.assertEqual(len(bam), 1)
        self.assertTrue(bam[0]["_detail_url"].endswith("id=1600&site=11"))
        alo = update_jobs.parse_alomrane_listing(
            '<a href="/Carrieres/Avis-topographe">Plus de détails</a>',
            "https://alomrane.gov.ma")
        self.assertEqual(len(alo), 1)


class TestRound3Sources(unittest.TestCase):
    """GST Fès-Meknès + MCINET (verified live 2026-12-29)."""

    def fixture(self, name):
        return (ROOT / "tests" / "fixtures" / name).read_text(encoding="utf-8")

    def test_gstfm_json_skips_test_session(self):
        items = update_jobs.parse_gstfm_json(
            self.fixture("gstfm_sample.json"),
            "https://recrutement.gst-fm.ma")
        self.assertEqual(len(items), 2)  # one per cadre, test skipped
        self.assertEqual(items[0]["deadline"], "2027-01-11T16:30:00")
        self.assertEqual(items[0]["exam_date"], "2027-01-24")
        self.assertEqual(items[0]["grade"], "Médecin 1er grade")
        self.assertEqual(items[0]["specialties"],
                         ["Médecine générale", "Pédiatrie"])
        self.assertIsNone(items[0]["positions"])  # not in API, not guessed

    def test_mcinet_grouped_block_only(self):
        items = update_jobs.parse_mcinet_listing(
            self.fixture("mcinet_sample.html"), "https://www.mcinet.gov.ma")
        self.assertEqual(len(items), 1)  # responsibility post skipped
        self.assertEqual(items[0]["deadline"], "2027-01-13T16:30:00")
        self.assertTrue(items[0]["pdf_url"].endswith("avis-concours-2026.pdf"))
