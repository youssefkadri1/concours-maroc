import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "generate_pages", ROOT / "scripts" / "generate_pages.py")
gp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gp)

JOB = {"slug": "technicien-sante", "title": "Technicien de 3ème grade",
       "organization": "Ministère de la Santé", "positions": 10,
       "deadline": "2027-01-15", "status": "active",
       "official_url": "https://example.ma/a"}
JOB2 = dict(JOB, slug="technicien-tiznit", organization="Province Tiznit")


class SeoTest(unittest.TestCase):
    def test_unique_bounded_title_with_org_and_year(self):
        a, b = gp.render_page(JOB, [JOB, JOB2], today="2026-12-30"), \
            gp.render_page(JOB2, [JOB, JOB2], today="2026-12-30")
        self.assertIn("Ministère de la Santé", a)
        self.assertIn("Province Tiznit", b)
        self.assertIn("og:image", a)
        self.assertIn("/concours-sante/", a)

    def test_landings_generated_and_in_sitemap(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            jobs_path = out / "jobs.json"
            jobs_path.write_text(json.dumps({"jobs": [JOB, JOB2]}))
            gp.generate(jobs_path, out, today="2026-12-30")
            sante = (out / "concours-sante" / "index.html").read_text()
            self.assertIn("technicien-sante", sante)
            self.assertIn("FAQPage", sante)
            self.assertNotIn("technicien-tiznit", sante)
            sitemap = (out / "sitemap.xml").read_text()
            for landing in gp.LANDINGS:
                self.assertIn(f"/{landing['slug']}/", sitemap)
                self.assertTrue((out / landing["slug"] / "index.html").exists())


if __name__ == "__main__":
    unittest.main()


class PreparationTest(unittest.TestCase):
    def test_preparation_section_sector_links(self):
        arch = [{"sector": "sante", "year": 2024, "title": "مباراة صحة سابقة",
                 "source_url": "https://example.ma/past"}]
        html = gp.render_page(JOB, [JOB], today="2026-12-30", archive_entries=arch)
        self.assertIn("التحضير لهذه المباراة", html)
        self.assertIn("/academy/sante/", html)
        self.assertIn("/guides/sante/", html)
        self.assertIn("مباراة صحة سابقة", html)
        self.assertIn("/preparation/", html)

    def test_preparation_honest_fallback_without_sector_qcm(self):
        job = dict(JOB, slug="prof-univ", title="Maître de conférences",
                   organization="Université Ibn Zohr")
        html = gp.render_page(job, [job], today="2026-12-30", archive_entries=[])
        self.assertIn("لا يوجد بعد قسم QCM خاص", html)
        self.assertIn("/academy/", html)
        self.assertIn("/guides/education/", html)
