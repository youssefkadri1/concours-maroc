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
BASE_URL = "https://wadifa.pages.dev"
STATIC_PATHS = ["/", "/about/", "/privacy/", "/terms/", "/contact/",
                "/academy/", "/academy/sante/", "/academy/mef/",
                "/academy/interieur/", "/academy/justice/", "/tools/", "/calendar/", "/guides/",
                "/guides/education/", "/guides/sante/", "/guides/justice/",
                "/guides/securite-defense/", "/guides/finances-douane/",
                "/guides/collectivites/", "/guides/administrateurs/",
                "/guides/techniciens/", "/archive/"]
FAVORITES_KEY = "cm_favorites"  # localStorage key, shared with front-end

STATUS_LABELS = {
    "active": "مباراة مفتوحة",
    "expired": "انتهى أجل الترشيح",
    "cancelled": "أُلغيت هذه المباراة",
}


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


def render_page(job, all_jobs, today=None):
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
<title>{esc(title)} | Concours Maroc</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta name="twitter:card" content="summary">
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
</body>
</html>
"""


def write_sitemap(jobs, out_dir):
    urls = [(BASE_URL + p, None) for p in STATIC_PATHS]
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
    out_dir.mkdir(parents=True, exist_ok=True)
    concours_dir = out_dir / "concours"
    wanted = {j["slug"] for j in jobs}

    for job in jobs:
        page_dir = concours_dir / job["slug"]
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(
            render_page(job, jobs, today=today), encoding="utf-8")

    # Remove stale slug dirs — strictly inside <out>/concours/.
    removed = []
    if concours_dir.is_dir():
        base = concours_dir.resolve()
        for child in concours_dir.iterdir():
            if child.is_dir() and child.name not in wanted \
                    and child.resolve().parent == base:
                shutil.rmtree(child)
                removed.append(child.name)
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
