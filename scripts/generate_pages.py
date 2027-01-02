#!/usr/bin/env python3
"""Generate static detail pages + sitemap.xml + robots.txt from jobs.json.

- One page per job at <out>/concours/<slug>/index.html (including expired /
  cancelled jobs, with their status stated plainly).
- Stale slug directories are removed, but only inside <out>/concours/.
- JobPosting JSON-LD is emitted ONLY for active jobs whose deadline is in
  the future and whose essential fields exist; it disappears automatically
  when a job expires or is cancelled.
- Arabic RTL pages, fully HTML/JSON escaped, only fields that exist are
  shown. Favourites use localStorage key "cm_favorites" (shared with the
  front-end; documented in docs/data-schema.md).

Usage: python3 scripts/generate_pages.py [--jobs PATH] [--out DIR]
Defaults: --jobs public/jobs.json --out public
"""

import argparse
import html
import json
import re
import shutil
import urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://wadifati.cv"
STATIC_PATHS = ["/", "/about/", "/privacy/", "/terms/", "/contact/",
                "/academy/", "/academy/sante/", "/academy/mef/",
                "/academy/interieur/", "/academy/justice/",
                "/academy/contentieux-administratif/", "/academy/sante-contentieux/", "/academy/sante-17-jours/", "/tools/", "/calendar/", "/guides/",
                "/guides/education/", "/guides/sante/", "/guides/justice/",
                "/guides/securite-defense/", "/guides/finances-douane/",
                "/guides/collectivites/", "/guides/administrateurs/",
                "/guides/techniciens/", "/archive/", "/preparation/"]
FAVORITES_KEY = "cm_favorites"  # localStorage key, shared with front-end

STATUS_LABELS = {
    "active": "مباراة مفتوحة",
    "expired": "انتهى أجل الترشيح",
    "cancelled": "أُلغيت هذه المباراة",
}

OG_IMAGE = BASE_URL + "/assets/img/og-cover.svg"

# Keyword landing pages: real active listings only, generated from jobs.json.
# match = lowercase substrings searched in title+organization+category.
LANDINGS = [
    {"slug": "concours-maroc-2027", "h1": "مباريات التوظيف بالمغرب 2027 — Concours Maroc",
     "title": "مباريات التوظيف بالمغرب 2027 | Concours Maroc",
     "intro": "جميع مباريات التوظيف المفتوحة حالياً بالمغرب من المصادر الرسمية، مرتبة بآخر أجل للترشيح. تحقق دائماً من الإعلان الرسمي قبل الترشيح.",
     "match": None, "guide": "/calendar/", "guide_label": "رزنامة المباريات التقريبية"},
    {"slug": "concours-sante", "h1": "مباراة وزارة الصحة والحماية الاجتماعية",
     "title": "مباراة وزارة الصحة 2027 — المناصب والآجال | Concours Maroc",
     "intro": "مباريات وزارة الصحة والمجموعات الصحية الترابية المفتوحة: أطباء، ممرضون، تقنيون ومتصرفون، مع آخر أجل ورابط الإعلان الرسمي.",
     "match": ["santé", "sante", "الصحة", "infirmier", "médecin", "pharmacien", "chirurgien"],
     "guide": "/guides/sante/", "guide_label": "دليل التحضير لمباراة الصحة"},
    {"slug": "concours-education", "h1": "مباراة التعليم والتكوين المهني بالمغرب",
     "title": "مباراة التعليم 2027 — الأساتذة والأطر | Concours Maroc",
     "intro": "مباريات التعليم العالي والجامعات والتكوين المهني (OFPPT) المفتوحة حالياً مع المناصب والآجال الرسمية.",
     "match": ["université", "universite", "الجامعة", "enseignement", "ofppt", "formation professionnelle", "maitre de conférences", "maître de conférences"],
     "guide": "/guides/education/", "guide_label": "دليل مباريات التعليم"},
    {"slug": "concours-justice", "h1": "مباراة وزارة العدل وكتابة الضبط",
     "title": "مباراة وزارة العدل 2027 | Concours Maroc",
     "intro": "مباريات وزارة العدل: منتدبون قضائيون، محررون وتقنيون، مع شروط وآجال الترشيح من المصدر الرسمي.",
     "match": ["justice", "العدل", "قضائي", "judiciaire"],
     "guide": "/guides/justice/", "guide_label": "دليل مباراة العدل"},
    {"slug": "concours-finances", "h1": "مباراة وزارة الاقتصاد والمالية والجمارك",
     "title": "مباراة الاقتصاد والمالية 2027 | Concours Maroc",
     "intro": "مباريات الاقتصاد والمالية والخزينة والجمارك وبنك المغرب المفتوحة، مرتبة بآخر أجل.",
     "match": ["finances", "المالية", "douane", "الجمارك", "trésorerie", "bank al-maghrib", "بنك المغرب"],
     "guide": "/guides/finances-douane/", "guide_label": "دليل المالية والجمارك"},
    {"slug": "concours-collectivites", "h1": "مباريات الجماعات الترابية والجهات",
     "title": "مباريات الجماعات الترابية 2027 | Concours Maroc",
     "intro": "مباريات الجماعات والعمالات والأقاليم والجهات المفتوحة حالياً: تقنيون، ممرضون، مهندسون ومتصرفون.",
     "match": ["الجماعات الترابية", "province", "préfecture", "commune", "région"],
     "guide": "/guides/collectivites/", "guide_label": "دليل الجماعات الترابية"},
    {"slug": "concours-techniciens", "h1": "مباريات التقنيين بالمغرب",
     "title": "مباريات التقنيين 2027 — الدرجة الثالثة والرابعة | Concours Maroc",
     "intro": "كل مباريات التقنيين المفتوحة (الدرجة الثالثة سلم 9 والرابعة سلم 8) من جميع القطاعات، مع الآجال والمناصب.",
     "match": ["technicien", "تقني"],
     "guide": "/guides/techniciens/", "guide_label": "دليل مباريات التقنيين"},
    {"slug": "concours-administrateurs", "h1": "مباريات المتصرفين بالمغرب",
     "title": "مباريات المتصرفين 2027 — الدرجة الثانية والثالثة | Concours Maroc",
     "intro": "مباريات المتصرفين من الدرجتين الثانية والثالثة المفتوحة في الوزارات والمؤسسات العمومية والجماعات.",
     "match": ["administrateur", "متصرف"],
     "guide": "/guides/administrateurs/", "guide_label": "دليل مباريات المتصرفين"},
    {"slug": "concours-bac", "h1": "مباريات التوظيف بالباكالوريا بالمغرب",
     "title": "مباريات بالباك 2027 — مساعدون إداريون وتقنيون | Concours Maroc",
     "intro": "مباريات الدرجات التي تُفتح عادة لحاملي الباكالوريا (مساعد إداري ومساعد تقني) المفتوحة حالياً؛ تحقق من الشهادة المطلوبة بالضبط في الإعلان الرسمي لكل مباراة.",
     "match": ["adjoint administratif", "adjoint technique", "مساعد إداري", "مساعد تقني"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},
    {"slug": "concours-licence", "h1": "مباريات التوظيف بالإجازة (Licence) بالمغرب",
     "title": "مباريات بالإجازة 2027 — متصرفون درجة ثالثة | Concours Maroc",
     "intro": "مباريات المتصرفين من الدرجة الثالثة (سلم 10) المفتوحة عادة لحاملي الإجازة، مع المناصب وآخر أجل؛ الشروط الدقيقة في الإعلان الرسمي.",
     "match": ["administrateur 3", "administrateur de 3", "administrateur de troisième", "متصرف من الدرجة الثالثة"],
     "guide": "/guides/administrateurs/", "guide_label": "دليل مباريات المتصرفين"},
    {"slug": "concours-master", "h1": "مباريات التوظيف بالماستر بالمغرب",
     "title": "مباريات بالماستر 2027 — متصرفون درجة ثانية ومهندسون | Concours Maroc",
     "intro": "مباريات المتصرفين من الدرجة الثانية والمهندسين وأساتذة التعليم العالي المفتوحة عادة لحاملي الماستر أو ما يعادله، مرتبة بآخر أجل.",
     "match": ["administrateur 2", "administrateur de 2", "administrateur de deuxième", "ingénieur d", "maître de conférences", "maitre de conférences"],
     "guide": "/guides/administrateurs/", "guide_label": "دليل مباريات المتصرفين"},
    {"slug": "concours-ingenieurs", "h1": "مباريات المهندسين بالمغرب",
     "title": "مباراة مهندس دولة 2027 — المناصب والآجال | Concours Maroc",
     "intro": "مباريات مهندسي الدولة من الدرجة الأولى المفتوحة في الوزارات ووكالات الأحواض المائية والمؤسسات العمومية.",
     "match": ["ingénieur", "ingenieur", "مهندس"],
     "guide": "/guides/techniciens/", "guide_label": "دليل المباريات التقنية والهندسية"},
    {"slug": "concours-ofppt", "h1": "مباريات مكتب التكوين المهني OFPPT",
     "title": "مباراة OFPPT 2027 — مكونون وأطر | Concours Maroc",
     "intro": "مباريات مكتب التكوين المهني وإنعاش الشغل المفتوحة: مكونون وأطر إدارية وتقنية، مع الآجال الرسمية.",
     "match": ["ofppt", "formation professionnelle", "التكوين المهني"],
     "guide": "/guides/education/", "guide_label": "دليل مباريات التعليم والتكوين"},
    {"slug": "concours-universites", "h1": "مباريات الجامعات المغربية",
     "title": "مباريات الجامعات 2027 — أساتذة وتقنيون ومتصرفون | Concours Maroc",
     "intro": "مباريات الجامعات المغربية المفتوحة: أساتذة محاضرون، تقنيون ومتصرفون في جميع الجامعات، مرتبة بآخر أجل.",
     "match": ["université", "universite", "الجامعة"],
     "guide": "/guides/education/", "guide_label": "دليل مباريات التعليم"},
    {"slug": "concours-agadir-souss", "h1": "مباريات التوظيف بأكادير وسوس ماسة",
     "title": "مباريات أكادير وسوس ماسة 2027 | Concours Maroc",
     "intro": "المباريات المفتوحة المرتبطة بأكادير وجهة سوس ماسة: جامعة ابن زهر، وكالات ومؤسسات الجهة، مع آخر أجل لكل مباراة.",
     "match": ["agadir", "ibn zohr", "souss", "سوس", "أكادير"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},
    {"slug": "concours-fes-meknes", "h1": "مباريات التوظيف بفاس ومكناس",
     "title": "مباريات فاس مكناس 2027 | Concours Maroc",
     "intro": "المباريات المفتوحة المرتبطة بفاس ومكناس وجهتهما، منها المجموعة الصحية الترابية فاس-مكناس ومؤسسات الجهة.",
     "match": ["fès", "fes", "meknès", "meknes", "فاس", "مكناس"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},
    {"slug": "concours-oujda-oriental", "h1": "مباريات التوظيف بوجدة والجهة الشرقية",
     "title": "مباريات وجدة والشرق 2027 | Concours Maroc",
     "intro": "المباريات المفتوحة المرتبطة بوجدة والجهة الشرقية: جامعة محمد الأول ومؤسسات الجهة، مع المناصب والآجال.",
     "match": ["oujda", "mohammed premier", "وجدة", "الشرقية"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},
    {"slug": "concours-tanger-tetouan", "h1": "مباريات التوظيف بطنجة وتطوان",
     "title": "مباريات طنجة تطوان الحسيمة 2027 | Concours Maroc",
     "intro": "المباريات المفتوحة المرتبطة بطنجة وتطوان وجهة الشمال: جامعة عبد المالك السعدي ومؤسسات الجهة.",
     "match": ["tanger", "tétouan", "tetouan", "abdelmalek essaâdi", "طنجة", "تطوان"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},
    {"slug": "concours-rabat-kenitra", "h1": "مباريات التوظيف بالرباط والقنيطرة",
     "title": "مباريات الرباط سلا القنيطرة 2027 | Concours Maroc",
     "intro": "المباريات المفتوحة المرتبطة بالرباط وسلا والقنيطرة: جامعتا محمد الخامس وابن طفيل ومؤسسات الجهة.",
     "match": ["rabat", "kénitra", "kenitra", "ibn tofail", "الرباط", "القنيطرة"],
     "guide": "/preparation/", "guide_label": "صفحة التحضير والمراجعة"},

]

# --- Per-concours preparation mapping -------------------------------------
# Each sector: keywords matched (lowercase) in title+organization+category,
# the sector guide, the sector QCM section when one exists (None = honest
# fallback to the general academy), the archive sector key in
# public/data-archive.json, and the real QCM count of that section.
SECTORS = [
    {"key": "sante", "label": "الصحة", "guide": "/guides/sante/",
     "academy": "/academy/sante/", "academy_label": "اختبارات QCM الصحة (200 سؤال بإجابات مستدلة)",
     "archive": "sante",
     "match": ["santé", "sante", "الصحة", "infirmier", "médecin", "medecin",
               "pharmacien", "chirurgien", "hospitalier", "ممرض", "طبيب"]},
    {"key": "justice", "label": "العدل", "guide": "/guides/justice/",
     "academy": "/academy/justice/", "academy_label": "اختبارات QCM العدل (64 سؤالاً بإجابات مستدلة)",
     "archive": "justice",
     "match": ["justice", "العدل", "قضائي", "judiciaire", "greffe", "كتابة الضبط", "pénitentiaire", "السجون"]},
    {"key": "finances", "label": "الاقتصاد والمالية والجمارك", "guide": "/guides/finances-douane/",
     "academy": "/academy/mef/", "academy_label": "اختبارات QCM المالية والجمارك (64 سؤالاً بإجابات مستدلة)",
     "archive": "finances",
     "match": ["finances", "المالية", "douane", "الجمارك", "trésorerie",
               "bank al-maghrib", "بنك المغرب", "impôts", "الضرائب", "inspecteur des finances"]},
    {"key": "education", "label": "التعليم والتكوين", "guide": "/guides/education/",
     "academy": None, "academy_label": None, "archive": "education",
     "match": ["université", "universite", "الجامعة", "enseignement", "ofppt",
               "formation professionnelle", "maître de conférences",
               "maitre de conferences", "أستاذ", "التعليم", "formateur"]},
    {"key": "securite", "label": "الأمن والدفاع", "guide": "/guides/securite-defense/",
     "academy": None, "academy_label": None, "archive": "securite",
     "match": ["police", "gendarmerie", "sûreté", "الأمن الوطني", "الدرك",
               "protection civile", "الوقاية المدنية", "forces armées", "القوات المسلحة"]},
    {"key": "collectivites", "label": "الداخلية والجماعات الترابية", "guide": "/guides/collectivites/",
     "academy": "/academy/interieur/", "academy_label": "اختبارات QCM الداخلية والجماعات (64 سؤالاً بإجابات مستدلة)",
     "archive": "collectivites",
     "match": ["الجماعات الترابية", "province", "préfecture", "prefecture",
               "commune", "région", "region", "الداخلية", "intérieur", "interieur"]},
    {"key": "techniciens", "label": "التقنيون", "guide": "/guides/techniciens/",
     "academy": None, "academy_label": None, "archive": "technique",
     "match": ["technicien", "تقني", "adjoint technique", "ingénieur", "ingenieur", "architecte", "مهندس"]},
    {"key": "administrateurs", "label": "المتصرفون", "guide": "/guides/administrateurs/",
     "academy": None, "academy_label": None, "archive": "administration",
     "match": ["administrateur", "متصرف", "cadre", "إطار"]},
]
GENERAL_SECTOR = {"key": "general", "label": "عام", "guide": "/guides/",
                  "academy": None, "academy_label": None, "archive": None, "match": []}


def detect_sector(job):
    hay = " ".join(str(job.get(k) or "") for k in
                   ("title", "organization", "category", "sector")).lower()
    for sector in SECTORS:
        if any(m in hay for m in sector["match"]):
            return sector
    return GENERAL_SECTOR


def _prep_html(job, archive_entries):
    """«التحضير لهذه المباراة»: honest links to what really exists."""
    sector = detect_sector(job)
    items = []
    if sector["key"] != "general":
        items.append(f'<li><a href="{sector["guide"]}">دليل التحضير لقطاع {esc(sector["label"])}</a>'
                     " — نظام المباراة، طبيعة الأسئلة، مواضيع سابقة وخطة مراجعة</li>")
    if sector["academy"]:
        items.append(f'<li><a href="{sector["academy"]}">{esc(sector["academy_label"])}</a>'
                     " + أسئلة شفوية ومواضيع إنشائية مقترحة</li>")
    else:
        if sector["key"] != "general":
            items.append(f"<li>لا يوجد بعد قسم QCM خاص بقطاع {esc(sector['label'])}؛ "
                         "الأقرب المتاح هو الأكاديمية العامة أسفله مع دليل القطاع أعلاه.</li>")
        items.append('<li><a href="/academy/">الأكاديمية العامة</a> — 50 سؤال QCM أصلياً '
                     "مع التصحيح والشرح (منطق، فرنسية، ثقافة عامة، معلوميات، ثقافة إدارية)</li>")
    past = [e for e in (archive_entries or [])
            if sector["archive"] and e.get("sector") == sector["archive"]][:3]
    if past:
        lis = "".join(
            f'<li>{esc(e.get("year") or "")} — {esc(e.get("title") or "")} '
            f'(<a href="{esc(e.get("source_url") or "/archive/")}" rel="noopener" '
            f'target="_blank">المصدر</a>)</li>' for e in past)
        items.append(f"<li>مباريات سابقة موثقة في نفس القطاع من "
                     f'<a href="/archive/">الأرشيف</a>:<ul>{lis}</ul></li>')
    elif sector["key"] != "general":
        items.append('<li>لا مباراة سابقة موثقة لهذا القطاع في <a href="/archive/">الأرشيف</a> بعد.</li>')
    if sector["key"] in ("justice", "administrateurs", "collectivites", "finances"):
        items.append('<li><a href="/academy/contentieux-administratif/">QCM المنازعات الإدارية والقضاء الشامل</a>'
                     " — 150 سؤالاً صعباً (إلغاء، تعويض، صفقات عمومية، ملك عام ونزع ملكية، وظيفة عمومية) بشرح مفصل</li>")
    if sector["key"] == "sante":
        items.append('<li><a href="/academy/sante-contentieux/">QCM القوانين والمنازعات الصحية</a>'
                     " — 60 سؤالاً صعباً (مسؤولية طبية، حقوق المرضى، منظومة صحية) بشرح مفصل</li>")
    items.append('<li><a href="/preparation/">صفحة التحضير المجمعة</a> — كل القطاعات ومسار مراجعة 30 يوماً · '
                 '<a href="/calendar/">رزنامة المباريات التقريبية</a></li>')
    items.append('<li>أدوات الترشيح: <a href="/tools/#cvCard">منشئ السيرة الذاتية</a> · '
                 '<a href="/tools/#letterCard">رسالة التحفيز وطلب الترشيح</a> · '
                 '<a href="/tools/#docsCard">لائحة الوثائق</a></li>')
    return ('<section><h2>🎓 التحضير لهذه المباراة</h2><ul>'
            + "\n".join(items) + "</ul>"
            "<p><small>أسئلة QCM تدريبية أصلية وليست أسئلة رسمية من المباراة؛ "
            "المرجع النهائي هو إعلان المباراة الرسمي.</small></p></section>")


def esc(value):
    return html.escape(str(value), quote=True)


def _js_json(data):
    # JSON safe to embed in a <script> block (no </script> breakout).
    text = json.dumps(data, ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _json_ld(data):
    return f'<script type="application/ld+json">{_js_json(data)}</script>'


def _fmt_date(iso):
    if not iso:
        return None
    if "T" in iso:
        d, t = iso.split("T", 1)
        return f"{d} — {t[:5]}"
    return iso


def _field_rows(job):
    rows = []

    def add(label, value):
        if value not in (None, "", []):
            rows.append((label, value))

    add("الجهة المنظمة", job.get("organization"))
    if job.get("positions"):
        add("عدد المناصب", job["positions"])
    add("الدرجة / الإطار", job.get("grade"))
    if job.get("scale"):
        add("السلم", job["scale"])
    add("التخصصات", "، ".join(job.get("specialties") or []))
    add("الشواهد المطلوبة", "، ".join(job.get("diplomas") or []))
    add("شروط الترشيح", job.get("conditions"))
    if job.get("age_min") or job.get("age_max"):
        add("السن", f"{job.get('age_min') or '—'} إلى {job.get('age_max') or '—'} سنة")
    add("المدينة", job.get("city"))
    add("الجهة", job.get("region"))
    add("القطاع", job.get("sector"))
    add("الصنف", job.get("category"))
    add("تاريخ النشر", _fmt_date(job.get("published_at")))
    add("آخر أجل لإيداع الترشيحات", _fmt_date(job.get("deadline")))
    add("تاريخ المباراة", _fmt_date(job.get("exam_date")))
    add("الوثائق المطلوبة", "، ".join(job.get("documents") or []))
    add("طريقة الترشيح", job.get("apply_method"))
    add("المصدر", job.get("source_name"))
    add("ملاحظة المصدر", job.get("source_note"))
    add("آخر تحقق من المعلومة", _fmt_date((job.get("last_verified_at") or "")[:10] or None))
    return rows


def _jobposting_ld(job, canonical, today):
    """JobPosting only for active, future-deadline jobs with essentials."""
    deadline = (job.get("deadline") or "")[:10]
    if job.get("status") != "active" or not deadline or deadline < today:
        return None
    if not job.get("title") or not job.get("organization"):
        return None
    data = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": job["title"],
        "description": job.get("conditions") or job["title"],
        "datePosted": (job.get("published_at") or job.get("first_seen_at") or "")[:10],
        "validThrough": job["deadline"],
        "employmentType": "FULL_TIME",
        "hiringOrganization": {"@type": "Organization", "name": job["organization"]},
        "url": canonical,
    }
    if job.get("city") or job.get("region"):
        data["jobLocation"] = {
            "@type": "Place",
            "address": {"@type": "PostalAddress",
                        "addressLocality": job.get("city") or job.get("region"),
                        "addressCountry": "MA"},
        }
    if not data["datePosted"]:
        del data["datePosted"]
    return data


def render_page(job, all_jobs, today=None, archive_entries=None):
    today = today or date.today().isoformat()
    slug = job["slug"]
    canonical = f"{BASE_URL}/concours/{slug}/"
    title = job.get("title") or "مباراة توظيف"
    status = job.get("status") or "active"
    status_label = STATUS_LABELS.get(status, status)
    desc_bits = [title]
    if job.get("organization"):
        desc_bits.append(job["organization"])
    if job.get("positions"):
        desc_bits.append(f"{job['positions']} منصب")
    if job.get("deadline"):
        desc_bits.append(f"آخر أجل: {_fmt_date(job['deadline'])}")
    description = " — ".join(str(b) for b in desc_bits)
    if len(description) > 160:
        description = description[:157].rsplit(" ", 1)[0] + "…"
    # Unique, bounded SEO title: grade/title + organization + deadline year,
    # so the many same-grade concours do not share one <title>.
    org_short = (job.get("organization") or "").split("(")[0].strip()
    suffix = ""
    if org_short and org_short.lower() not in title.lower():
        suffix += f" — {org_short}"
    if job.get("positions"):
        suffix += f" — {job['positions']} منصب"
    if job.get("deadline"):
        suffix += f" (آخر أجل {_fmt_date(job['deadline'])[:10]})"
    # Keep the distinguishing suffix (org/posts/deadline) whole; shorten the
    # generic title part instead so same-grade pages keep unique titles.
    # Drop generic prefixes so the distinguishing part (grade/specialty)
    # survives truncation instead of "Avis de concours de recrutement de…".
    head = title
    for prefix in ("Avis de concours de recrutement de ",
                   "Avis de concours de recrutement d'",
                   "Avis de concours de recrutement d\u2019",
                   "Concours de recrutement de ", "Concours de recrutement : ",
                   "Concours de recrutement - ", "Avis de concours ",
                   "Appel à candidature pour le recrutement d'un(e) ",
                   "Appel à candidature pour le recrutement de ",
                   "Publication de la liste des convoqués pour l'examen écrit du concours de recrutement d'un ",
                   "Publication de la liste des convoqués pour l'examen écrit du concours de recrutement d'une ",
                   "Publication de la liste des résultats pour le concours de recrutement d'un "):
        if head.lower().startswith(prefix.lower()):
            head = head[len(prefix):].strip(" :-")
            head = head[:1].upper() + head[1:]
            break
    budget = 125 - len(suffix)
    if len(head) > budget:
        head = head[:max(budget - 1, 10)].rsplit(" ", 1)[0] + "…"
    seo_title = head + suffix

    share_text = urllib.parse.quote(f"{title}\n{canonical}")
    share_url = urllib.parse.quote(canonical, safe="")
    similar = [j for j in all_jobs if j.get("slug") != slug and (
        (job.get("organization") and j.get("organization") == job["organization"]) or
        set(job.get("specialties") or []) & set(j.get("specialties") or []))][:5]

    rows_html = "\n".join(
        f"<tr><th>{esc(label)}</th><td>{esc(value)}</td></tr>"
        for label, value in _field_rows(job))
    similar_html = ""
    if similar:
        items = "\n".join(
            f'<li><a href="/concours/{esc(j["slug"])}/">{esc(j.get("title") or j["slug"])}</a>'
            f' — {esc(_fmt_date(j.get("deadline")) or "")}</li>' for j in similar)
        similar_html = f"<section><h2>مباريات مشابهة</h2><ul>{items}</ul></section>"

    official = job.get("official_url") or job.get("source_url")
    official_html = (f'<p><a class="btn" href="{esc(official)}" rel="noopener" '
                     f'target="_blank">الإعلان الرسمي والمصدر</a></p>') if official else ""
    pdf_html = (f'<p><a href="{esc(job["pdf_url"])}" rel="noopener" target="_blank">'
                f'قرار / إعلان المباراة (PDF)</a></p>') if job.get("pdf_url") else ""

    breadcrumb_ld = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "المباريات",
             "item": BASE_URL + "/#jobs"},
            {"@type": "ListItem", "position": 3, "name": title, "item": canonical},
        ],
    }
    posting_ld = _jobposting_ld(job, canonical, today)
    ld_html = _json_ld(breadcrumb_ld) + ("\n" + _json_ld(posting_ld) if posting_ld else "")

    deadline_js = _js_json(job.get("deadline") or "")
    slug_js = _js_json(slug)
    title_js = _js_json(title)

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(seo_title)} | Concours Maroc</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(seo_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:site_name" content="Concours Maroc">
<meta property="og:locale" content="ar_MA">
<meta property="og:image" content="{OG_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<meta name="robots" content="index,follow">
<link rel="stylesheet" href="/assets/css/app.css">
<style>
body{{font-family:system-ui,Arial,sans-serif;margin:0;background:#f4f7f6;color:#172d29}}
main{{max-width:860px;margin:auto;padding:24px 5%;line-height:1.9}}
table{{width:100%;border-collapse:collapse;background:#fff}}
th,td{{border:1px solid #e0e8e3;padding:10px;text-align:right;vertical-align:top}}
th{{width:34%;background:#eef4f1}}
.btn{{display:inline-block;background:#176c51;color:#fff;border-radius:8px;padding:10px 18px;text-decoration:none}}
.status{{font-weight:bold}} .share a{{margin-inline-end:12px}}
</style>
{ld_html}
</head>
<body>
<main>
<nav aria-label="breadcrumb"><a href="/">الرئيسية</a> / <a href="/#jobs">المباريات</a> / {esc(title)}</nav>
<h1>{esc(title)}</h1>
<p class="status">{esc(status_label)}</p>
<p id="countdown" aria-live="polite"></p>
<table>{rows_html}</table>
{official_html}
{pdf_html}
<p>
<button id="fav" type="button">☆ إضافة إلى المفضلة</button>
<button id="ics" type="button">إضافة آخر أجل إلى التقويم (.ics)</button>
</p>
<p class="share">مشاركة:
<a href="https://wa.me/?text={share_text}" rel="noopener" target="_blank">WhatsApp</a>
<a href="https://t.me/share/url?url={share_url}&amp;text={urllib.parse.quote(title)}" rel="noopener" target="_blank">Telegram</a>
<a href="https://www.facebook.com/sharer/sharer.php?u={share_url}" rel="noopener" target="_blank">Facebook</a>
</p>
{similar_html}
{_prep_html(job, archive_entries)}
<nav aria-label="أقسام المباريات"><h2>تصفح المباريات حسب القطاع</h2><p>
<a href="/concours-maroc-2027/">كل المباريات المفتوحة</a> ·
<a href="/concours-sante/">الصحة</a> · <a href="/concours-education/">التعليم</a> ·
<a href="/concours-justice/">العدل</a> · <a href="/concours-finances/">المالية</a> ·
<a href="/concours-collectivites/">الجماعات الترابية</a> ·
<a href="/concours-techniciens/">التقنيون</a> · <a href="/concours-administrateurs/">المتصرفون</a> ·
<a href="/concours-bac/">مباريات بالباك</a> · <a href="/concours-licence/">بالإجازة</a> ·
<a href="/concours-master/">بالماستر</a> · <a href="/concours-ingenieurs/">المهندسون</a> ·
<a href="/academy/">أكاديمية التحضير</a> · <a href="/guides/">أدلة القطاعات</a></p></nav>
<p><small>معلومات مجمعة من المصدر الرسمي أعلاه؛ تحقق دائماً من الإعلان الرسمي قبل الترشيح. آخر تحقق: {esc(_fmt_date((job.get('last_verified_at') or '')[:10] or None) or '—')}</small></p>
</main>
<script>
(function(){{
var deadline={deadline_js}, slug={slug_js}, title={title_js};
var el=document.getElementById('countdown');
function tick(){{
  if(!deadline){{el.textContent='';return;}}
  var ms=new Date(deadline.replace(' ','T'))-new Date();
  if(ms<=0){{el.textContent='انتهى أجل الترشيح.';return;}}
  var d=Math.floor(ms/864e5),h=Math.floor(ms%864e5/36e5),m=Math.floor(ms%36e5/6e4);
  el.textContent='الوقت المتبقي للترشيح: '+d+' يوم و '+h+' ساعة و '+m+' دقيقة';
}}
tick(); setInterval(tick,60000);
var KEY={json.dumps(FAVORITES_KEY)};
function favs(){{try{{return JSON.parse(localStorage.getItem(KEY))||[]}}catch(e){{return[]}}}}
var btn=document.getElementById('fav');
function paint(){{btn.textContent=favs().indexOf(slug)>=0?'★ في المفضلة':'☆ إضافة إلى المفضلة';}}
btn.addEventListener('click',function(){{
  var f=favs(),i=f.indexOf(slug);
  if(i>=0){{f.splice(i,1)}}else{{f.push(slug)}}
  localStorage.setItem(KEY,JSON.stringify(f)); paint();
}});
paint();
document.getElementById('ics').addEventListener('click',function(){{
  if(!deadline){{return;}}
  var dt=deadline.replace(/[-:]/g,'').replace('T','T').slice(0,15);
  if(dt.length===8){{dt+='T235900';}}
  var ics=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//ConcoursMaroc//FR','BEGIN:VEVENT',
    'UID:'+slug+'@concours-maroc','DTSTART:'+dt,
    'SUMMARY:آخر أجل — '+title,'URL:'+location.href,'END:VEVENT','END:VCALENDAR'].join('\\r\\n');
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([ics],{{type:'text/calendar'}}));
  a.download=slug+'.ics'; a.click(); URL.revokeObjectURL(a.href);
}});
}})();
</script>
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "4e5f01bc3ddd4e7a96da1f060bf96a5f"}}'></script>
</body>
</html>
"""


def _landing_jobs(landing, jobs, today):
    active = [j for j in jobs if j.get("status") == "active"
              and (j.get("deadline") or "")[:10] >= today]
    if landing["match"]:
        def hit(j):
            hay = " ".join(str(j.get(k) or "") for k in
                           ("title", "organization", "category")).lower()
            return any(m in hay for m in landing["match"])
        active = [j for j in active if hit(j)]
    return sorted(active, key=lambda j: j.get("deadline") or "9999")


def render_landing(landing, jobs, today=None):
    today = today or date.today().isoformat()
    canonical = f"{BASE_URL}/{landing['slug']}/"
    items = _landing_jobs(landing, jobs, today)
    total_posts = sum(j.get("positions") or 0 for j in items)
    desc = (f"{landing['intro']} {len(items)} مباراة مفتوحة"
            + (f" بمجموع {total_posts} منصباً" if total_posts else "")
            + "، محدثة من المصادر الرسمية.")
    rows = "\n".join(
        f'<li><a href="/concours/{esc(j["slug"])}/">{esc(j.get("title") or j["slug"])}</a>'
        f' — {esc(j.get("organization") or "")}'
        + (f' · {esc(j["positions"])} منصب' if j.get("positions") else "")
        + f' · آخر أجل: {esc(_fmt_date(j.get("deadline")) or "—")}</li>'
        for j in items)
    empty = "" if items else "<p>لا مباراة مفتوحة في هذا القسم حالياً؛ تابع الصفحة الرئيسية لآخر الإعلانات.</p>"
    faq = [
        ("كيف أترشح لهذه المباريات؟",
         "افتح صفحة المباراة ثم رابط الإعلان الرسمي، واتبع طريقة الترشيح والوثائق كما هي في الإعلان قبل آخر أجل."),
        ("هل المعلومات محدثة؟",
         "تُجلب المباريات دورياً من المصادر الرسمية وتُتحقق آجالها؛ المصدر الرسمي يبقى المرجع النهائي."),
        ("كيف أستعد للمباراة؟",
         "راجع دليل القطاع وأكاديمية التحضير في الموقع: اختبارات QCM أصلية مع الشرح والمراجع."),
    ]
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q,
                              "acceptedAnswer": {"@type": "Answer", "text": a}}
                             for q, a in faq]}
    list_ld = {"@context": "https://schema.org", "@type": "ItemList",
               "name": landing["h1"],
               "itemListElement": [
                   {"@type": "ListItem", "position": i + 1,
                    "url": f"{BASE_URL}/concours/{j['slug']}/",
                    "name": j.get("title") or j["slug"]}
                   for i, j in enumerate(items[:30])]}
    faq_html = "\n".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in faq)
    other = " · ".join(
        f'<a href="/{l["slug"]}/">{esc(l["h1"])}</a>'
        for l in LANDINGS if l["slug"] != landing["slug"])
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(landing['title'])}</title>
<meta name="description" content="{esc(desc[:160])}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(landing['title'])}">
<meta property="og:description" content="{esc(desc[:160])}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:site_name" content="Concours Maroc">
<meta property="og:locale" content="ar_MA">
<meta property="og:image" content="{OG_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<meta name="robots" content="index,follow">
<link rel="stylesheet" href="/assets/css/app.css">
<style>body{{font-family:system-ui,Arial,sans-serif;margin:0;background:#f4f7f6;color:#172d29}}
main{{max-width:860px;margin:auto;padding:24px 5%;line-height:1.9}}li{{margin-bottom:10px}}</style>
{_json_ld(list_ld)}
{_json_ld(faq_ld)}
{_json_ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": BASE_URL + "/"}, {"@type": "ListItem", "position": 2, "name": landing["h1"], "item": canonical}]})}
</head>
<body>
<main>
<nav aria-label="breadcrumb"><a href="/">الرئيسية</a> / {esc(landing['h1'])}</nav>
<h1>{esc(landing['h1'])}</h1>
<p>{esc(landing['intro'])}</p>
<p><strong>{len(items)} مباراة مفتوحة</strong>{f' · مجموع المناصب المعلنة: {total_posts}' if total_posts else ''} · آخر تحديث: {esc(today)}</p>
{empty}
<ul>
{rows}
</ul>
<p><a href="{esc(landing['guide'])}">{esc(landing['guide_label'])}</a> · <a href="/academy/">أكاديمية التحضير والاختبارات</a> · <a href="/#eligibility">شنو نقدر ندوز بالشهادة ديالي؟</a></p>
<h2>أسئلة شائعة</h2>
{faq_html}
<nav aria-label="أقسام أخرى"><h2>أقسام المباريات</h2><p>{other}</p></nav>
<p><small>منصة مستقلة غير تابعة لأي جهة حكومية؛ تحقق دائماً من الإعلان الرسمي قبل الترشيح.</small></p>
</main>
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "4e5f01bc3ddd4e7a96da1f060bf96a5f"}}'></script>
</body>
</html>
"""


def write_sitemap(jobs, out_dir):
    urls = [(BASE_URL + p, None) for p in STATIC_PATHS]
    urls += [(f"{BASE_URL}/{l['slug']}/", date.today().isoformat())
             for l in LANDINGS]
    for job in jobs:
        lastmod = (job.get("last_verified_at") or job.get("first_seen_at") or "")[:10] or None
        urls.append((f"{BASE_URL}/concours/{job['slug']}/", lastmod))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{html.escape(url)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{html.escape(lastmod)}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (out_dir / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_robots(out_dir):
    (out_dir / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")


_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def generate(jobs_path, out_dir, today=None):
    jobs_path, out_dir = Path(jobs_path), Path(out_dir)
    try:
        doc = json.loads(jobs_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {"jobs": []}
    jobs = [j for j in doc.get("jobs", []) if j.get("slug") and _SLUG_RE.match(j["slug"])]
    archive_entries = []
    try:
        archive_doc = json.loads(
            (out_dir / "data-archive.json").read_text(encoding="utf-8"))
        archive_entries = archive_doc.get("entries", [])
    except (OSError, ValueError):
        archive_entries = []
    out_dir.mkdir(parents=True, exist_ok=True)
    concours_dir = out_dir / "concours"
    wanted = {j["slug"] for j in jobs}

    for job in jobs:
        page_dir = concours_dir / job["slug"]
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(
            render_page(job, jobs, today=today, archive_entries=archive_entries), encoding="utf-8")

    # Remove stale slug dirs — strictly inside <out>/concours/.
    removed = []
    if concours_dir.is_dir():
        base = concours_dir.resolve()
        for child in concours_dir.iterdir():
            if child.is_dir() and child.name not in wanted \
                    and child.resolve().parent == base:
                shutil.rmtree(child)
                removed.append(child.name)
    for landing in LANDINGS:
        page_dir = out_dir / landing["slug"]
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(
            render_landing(landing, jobs, today=today), encoding="utf-8")
    write_sitemap(jobs, out_dir)
    write_robots(out_dir)
    return {"pages": len(jobs), "removed_stale": removed}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", default=str(ROOT / "public" / "jobs.json"))
    ap.add_argument("--out", default=str(ROOT / "public"))
    args = ap.parse_args(argv)
    result = generate(args.jobs, args.out)
    print(f"generated {result['pages']} concours page(s); "
          f"removed stale: {result['removed_stale'] or 'none'}; "
          "sitemap.xml + robots.txt written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
