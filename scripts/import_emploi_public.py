#!/usr/bin/env python3
"""Import emploi-public.ma listings extracted through a real browser.

emploi-public.ma is unreachable from GitHub Actions, Cloudflare egress and
the dev environment (connection timeouts), but opens normally in a cloud
browser. The scheduled run therefore works in two steps:

1. A browser task opens the first pages of the three categories and saves
   data/emploi-public-browser.json (kept in the repo as an audit trail).
2. This script converts that extraction into the site's job schema and
   merges it into public/jobs.json with the same quality rules as every
   other source: nothing guessed, incomplete items go to data/review.json
   unpublished, duplicates against ALL existing sources are dropped,
   deadline extensions / cancellations are recorded in history[], expired
   jobs are archived, and other sources' jobs are never deleted.

Expected extraction format (see docs/emploi-public-browser.md):

    {
      "fetched_at": "2026-12-29T13:30:00Z",
      "pages_per_category": 3,
      "items": [
        {"category": "service_etat", "title": "...", "institution": "...",
         "posts": 13, "deadline_text": "13 Janvier 2027 - 16:30",
         "code": "45399/26",
         "url": "https://www.emploi-public.ma/fr/concours/details/<uuid>"}
      ]
    }

A bare JSON list of items is also accepted. `posts` may be an int or text
("13 postes"). Only descriptive metadata + the official detail link are
published; no announcement body text is copied.

CLI:
  python3 scripts/import_emploi_public.py [--input PATH] [--dry-run]
                                          [--no-generate]
"""

import argparse
import copy
import json
import re
import sys
import unicodedata
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import update_jobs as uj  # noqa: E402

EXTRACTION_PATH = ROOT / "data" / "emploi-public-browser.json"
SOURCE_KEY = "emploi-public-browser"
SOURCE_NAME = "emploi-public.ma"
SECTOR = "القطاع العام"

CATEGORIES = {
    "service_etat": "مصالح الدولة",
    "collec": "الجماعات الترابية",
    "etab_publics": "المؤسسات والمقاولات العمومية",
}
_CATEGORY_ALIASES = {label: label for label in CATEGORIES.values()}
_CATEGORY_ALIASES.update(CATEGORIES)


def _clean_text(value):
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    return text or None


def _norm_key_text(value):
    """Normalise a title/organisation for cross-source duplicate matching."""
    text = unicodedata.normalize("NFKD", value or "")
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    # Strip the boilerplate prefix emploi-public puts on every title, so it
    # matches the same concours announced on the institution's own site.
    text = re.sub(
        r"^(avis de )?(concours de recrutement|concours|recrutement)"
        r"( de| d'| des)?\s+", "", text)
    text = re.sub(r"\bechelle\s*\d+\b", " ", text)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _parse_posts(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if value is None:
        return None
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m and int(m.group()) > 0 else None


def _grade_of(title):
    m = re.search(
        r"((?:Administrateur|Technicien|Ingénieur d['’]Etat|"
        r"Adjoint technique|Cadre(?: de gestion et d['’]encadrement)?|"
        r"Inspecteur|Rédacteur|Secrétaire)"
        r"(?:\s+\d+(?:er|ème|eme)\s+grade|\s+[A-Z])?)",
        title or "", re.IGNORECASE)
    if not m:
        return None
    grade = " ".join(m.group(1).split()).strip(" -")
    return grade or None


_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE)
_SEQUENTIAL = ("0123456789abcdef", "fedcba9876543210")


def _suspicious_uuid(url):
    """True when the detail URL's UUID looks fabricated, not copied.

    Browser extraction twice returned invented UUIDs (long zero runs,
    sequential hex). A real emploi-public UUID is random hex; a run of
    4+ identical characters or a 6+ sequential hex run is a fabrication
    marker, so the item is routed to review unpublished instead."""
    m = _UUID_RE.search(url or "")
    if not m:
        return False
    compact = m.group().replace("-", "").lower()
    if re.search(r"(.)\1{3,}", compact):
        return True
    for seq in _SEQUENTIAL:
        for i in range(len(seq) - 5):
            if seq[i:i + 6] in compact:
                return True
    return False


def convert_item(item):
    """One extracted browser item -> raw job dict for uj.merge_jobs.

    Returns (raw, category_label). Missing/unparseable fields stay None;
    merge_jobs routes those to review, unpublished."""
    title = _clean_text(item.get("title"))
    organization = _clean_text(item.get("institution")
                               or item.get("organization"))
    deadline = uj.parse_date(_clean_text(item.get("deadline_text"))
                             or _clean_text(item.get("deadline")))
    category_key = _clean_text(item.get("category"))
    if category_key not in CATEGORIES:
        category_key = None
    # Extracted detail UUIDs proved unreliable: spot-checks opened a
    # different concours, and two pages returned fabricated UUIDs. Only
    # items explicitly marked verified_detail_url (cross-checked in the
    # browser) publish their detail link. Every other item publishes the
    # official category list URL with a clear note, keeps the extracted
    # URL only in the raw audit file, and takes its identity from
    # title+organisation+deadline.
    detail_url = _clean_text(item.get("url") or item.get("source_url"))
    url, source_note, identity_key = None, None, None
    if item.get("verified_detail_url") is True and detail_url:
        host = urllib.parse.urlsplit(detail_url).netloc.lower()
        if host in ("emploi-public.ma", "www.emploi-public.ma") \
                and not _suspicious_uuid(detail_url):
            url = detail_url
        # verified but non-official/fabricated -> url stays None -> review
    elif category_key:
        url = ("https://www.emploi-public.ma/fr/concours-liste"
               f"?stat={category_key}")
        source_note = ("رابط المصدر هو قائمة الفئة في emploi-public.ma؛ "
                       "رابط تفاصيل هذه المباراة غير متحقق منه بعد، "
                       "ابحث عنها في القائمة الرسمية")
        identity_key = "|".join((
            _norm_key_text(title), _norm_key_text(organization),
            uj.date_part(deadline) or ""))
    raw = {
        "title": title,
        "organization": organization,
        "positions": _parse_posts(item.get("posts", item.get("positions"))),
        "grade": _grade_of(title),
        "scale": uj._scale_of(title),
        "specialties": [],
        "city": _clean_text(item.get("city")),
        "region": None,
        "published_at": uj.parse_date(_clean_text(item.get("published_text"))),
        "deadline": deadline,
        "exam_date": uj.parse_date(_clean_text(item.get("exam_text"))),
        "cancelled": bool(uj._CANCEL_RE.search(title or "")),
        "source_url": url,
        "official_url": url,
        "source_note": source_note,
        "identity_key": identity_key,
        "pdf_url": _clean_text(item.get("pdf_url")),
    }
    category = _CATEGORY_ALIASES.get(
        _clean_text(item.get("category")) or "", None)
    return raw, category


def _dedupe_key(raw):
    return (_norm_key_text(raw.get("title")),
            _norm_key_text(raw.get("organization")),
            uj.date_part(raw.get("deadline")))


def import_document(existing_jobs, doc, seen_at):
    """Merge one browser extraction into existing jobs.

    Returns (jobs, review_items, stats). Pure: no file I/O, inputs are
    deep-copied so callers can diff or discard (dry-run)."""
    if isinstance(doc, list):
        doc = {"items": doc}
    items = doc.get("items") or []
    jobs = copy.deepcopy(existing_jobs)

    # Cross-source duplicate index over everything already published.
    existing_keys = {}
    for job in jobs:
        key = (_norm_key_text(job.get("title")),
               _norm_key_text(job.get("organization")),
               uj.date_part(job.get("deadline")))
        if key[0] and key[2]:
            existing_keys.setdefault(key, job)
    existing_urls = {uj.clean_url(j["source_url"]) for j in jobs
                     if j.get("source_url")}

    stats = {"items_found": len(items), "new": 0, "updated": 0,
             "cancelled": 0, "review": 0, "duplicates": 0, "active": 0}
    review = []
    seen_batch_urls, seen_batch_keys = set(), set()
    by_category = {}

    for item in items:
        if not isinstance(item, dict):
            stats["review"] += 1
            review.append({"reason": "extraction item is not an object",
                           "source_name": SOURCE_NAME, "seen_at": seen_at,
                           "raw": {"title": None, "organization": None,
                                   "positions": None, "deadline": None,
                                   "exam_date": None, "source_url": None,
                                   "pdf_url": None}})
            continue
        raw, category = convert_item(item)
        # Only detail URLs identify a concours; category list URLs are
        # shared by every item in the category and must not dedupe.
        url_key = uj.clean_url(raw["source_url"]) \
            if raw["source_url"] and "/details/" in raw["source_url"] \
            else None
        key = _dedupe_key(raw)
        # Duplicate inside the extraction itself (same concours listed in
        # two categories, or a page overlap): keep the first occurrence.
        if (url_key and url_key in seen_batch_urls) or \
                (key[0] and key[2] and key in seen_batch_keys):
            stats["duplicates"] += 1
            continue
        if url_key:
            seen_batch_urls.add(url_key)
        if key[0] and key[2]:
            seen_batch_keys.add(key)
        # Duplicate of another source's job (same title/institution/
        # deadline, different URL): keep the existing record untouched.
        # Same URL means it is our own earlier import -> let merge_jobs
        # update it (extension/cancellation history).
        if key[0] and key[2] and key in existing_keys \
                and url_key not in existing_urls:
            stats["duplicates"] += 1
            continue
        by_category.setdefault(category, []).append(raw)

    for category, group in by_category.items():
        meta = {"source_name": SOURCE_NAME, "sector": SECTOR,
                "category": category}
        jobs, group_review, group_stats = uj.merge_jobs(
            jobs, group, meta, seen_at)
        review.extend(group_review)
        for k in ("new", "updated", "cancelled", "review"):
            stats[k] += group_stats[k]

    today = seen_at[:10]
    stats["active"] = sum(
        1 for j in jobs
        if j.get("source_name") == SOURCE_NAME
        and j.get("status") == "active"
        and uj.date_part(j.get("deadline")) >= today)
    stats["publishable"] = stats["items_found"] - stats["review"] \
        - stats["duplicates"]
    return jobs, review, stats


def run(args):
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"extraction file not found: {input_path}", file=sys.stderr)
        return 2
    try:
        doc = json.loads(input_path.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"invalid extraction JSON: {e}", file=sys.stderr)
        return 2
    if isinstance(doc, list):
        doc = {"items": doc}
    fetched_at = _clean_text(doc.get("fetched_at")) or uj.now_iso()
    seen_at = fetched_at if re.match(r"\d{4}-\d{2}-\d{2}T", fetched_at) \
        else uj.now_iso()

    existing = uj.load_json(uj.JOBS_PATH, {"updated_at": None, "jobs": []})
    jobs, review, stats = import_document(
        existing.get("jobs", []), doc, seen_at)

    status = uj.load_json(uj.STATUS_PATH, {"sources": {}})
    status.setdefault("sources", {})
    status["sources"][SOURCE_KEY] = {
        "enabled": True,
        "method": "browser extraction (emploi-public unreachable from "
                  "GitHub Actions / Cloudflare egress)",
        "last_attempt_at": seen_at,
        "last_success_at": seen_at,
        "last_error": None,
        "pages_per_category": doc.get("pages_per_category"),
        "items_found": stats["items_found"],
        "publishable": stats["publishable"],
        "active": stats["active"],
        "new": stats["new"], "updated": stats["updated"],
        "cancelled": stats["cancelled"], "review": stats["review"],
        "duplicates": stats["duplicates"],
    }
    status["updated_at"] = uj.now_iso()
    status["total_jobs"] = len(jobs)
    status["active_jobs"] = sum(
        1 for j in jobs if j.get("status") == "active")

    if args.dry_run:
        print(json.dumps({"dry_run": True, "fetched_at": fetched_at,
                          "stats": stats, "total_jobs": len(jobs),
                          "active_jobs": status["active_jobs"],
                          "review_items": len(review)},
                         ensure_ascii=False, indent=2))
        return 0

    # Keep the extraction in the repo as an audit trail, normalised.
    audit = {"fetched_at": fetched_at,
             "pages_per_category": doc.get("pages_per_category"),
             "source": "https://www.emploi-public.ma/fr/concours-liste",
             "rejected_pages": doc.get("rejected_pages") or [],
             "detail_url_policy": doc.get("detail_url_policy"),
             "items": doc.get("items") or []}
    uj.atomic_write_json(EXTRACTION_PATH, audit)
    uj.atomic_write_json(uj.JOBS_PATH,
                         {"updated_at": uj.now_iso(), "jobs": jobs})
    uj.atomic_write_json(uj.STATUS_PATH, status)

    if review:
        review_doc = uj.load_json(uj.REVIEW_PATH,
                                  {"updated_at": None, "items": []})
        known = {json.dumps(i.get("raw"), sort_keys=True)
                 for i in review_doc["items"]}
        for item in review:
            if json.dumps(item["raw"], sort_keys=True) not in known:
                review_doc["items"].append(item)
        review_doc["items"] = review_doc["items"][-500:]
        review_doc["updated_at"] = uj.now_iso()
        uj.atomic_write_json(uj.REVIEW_PATH, review_doc)

    if not args.no_generate:
        import generate_pages
        import social_preview
        generate_pages.generate(uj.JOBS_PATH, ROOT / "public")
        social_preview.write_drafts(uj.JOBS_PATH,
                                    ROOT / "data" / "social-drafts.md")
    print(f"emploi-public-browser: {stats} -> {len(jobs)} jobs "
          f"({status['active_jobs']} active)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", default=str(EXTRACTION_PATH),
                    help="browser extraction JSON "
                         "(default data/emploi-public-browser.json)")
    ap.add_argument("--dry-run", action="store_true",
                    help="convert and merge in memory; write nothing")
    ap.add_argument("--no-generate", action="store_true",
                    help="skip detail-page/sitemap regeneration")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
