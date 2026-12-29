#!/usr/bin/env python3
"""Fetch public job-competition listings and maintain public/jobs.json.

Design rules (see docs/data-schema.md):
- Python standard library only. No secrets, no login, no CAPTCHA bypass, ever.
- Each source is independent: a failing source never erases existing data and
  never stops the other sources. Writes are atomic (tmp file + os.replace).
- robots.txt is fetched and honoured when reachable. If it cannot be fetched
  (timeout / network error), we record that fact in public/data-status.json
  and proceed cautiously against public listing pages only, at a low rate,
  with an identifiable User-Agent. Rationale: the pages are public, we do not
  circumvent any technical measure, and any 403/429 from the site stops that
  source immediately. A 404 for robots.txt means "no restrictions" per the
  robots exclusion standard. If robots.txt disallows a URL, we skip it.
- Incomplete items (no title, no deadline, or no URL) go to data/review.json
  and are never published. Nothing is guessed: unknown fields stay null/[].

CLI:
  python3 scripts/update_jobs.py [--dry-run] [--source NAME] [--max-pages N]
  python3 scripts/update_jobs.py --offline-fixture tests/fixtures/x.html
      Parse a local HTML file and print the result as JSON to stdout only.
      Writes nothing, so test data can never pollute public/.
"""

import argparse
import hashlib
import html.parser
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES_PATH = ROOT / "scripts" / "sources.json"
JOBS_PATH = ROOT / "public" / "jobs.json"
STATUS_PATH = ROOT / "public" / "data-status.json"
REVIEW_PATH = ROOT / "data" / "review.json"

USER_AGENT = "ConcoursMarocBot/1.0 (+https://github.com/youssefkadri1/concours-maroc)"
TIMEOUT_S = 20
MAX_RETRIES = 2          # retries after the first attempt
DEFAULT_DELAY_S = 2.0    # minimum delay between requests to a source
DEFAULT_MAX_PAGES = 5    # per category

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def clean_url(url):
    """Normalise a URL for identity hashing: drop fragment and tracking params."""
    parts = urllib.parse.urlsplit(url.strip())
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query)
             if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    return urllib.parse.urlunsplit((
        parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/") or "/",
        urllib.parse.urlencode(query), ""))


def stable_id(source_url, title=None, organization=None, deadline=None):
    if source_url:
        key = clean_url(source_url)
    else:
        key = "|".join(x or "" for x in (title, organization, deadline))
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def slugify(text, fallback_hash=""):
    """Safe ASCII slug. Arabic titles latinize poorly, so a short hash is
    appended whenever the latinized part is too short or a hash is given."""
    norm = unicodedata.normalize("NFKD", text or "")
    ascii_text = norm.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")[:70].strip("-")
    if len(slug) < 8:
        slug = ("concours-" + slug).strip("-")
    if fallback_hash:
        slug = f"{slug}-{fallback_hash[:6]}"
    return slug or "concours"


FRENCH_MONTHS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4,
    "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12,
    "decembre": 12,
}
_MONTH_RE = "|".join(sorted(FRENCH_MONTHS, key=len, reverse=True))
_DATE_FR_RE = re.compile(
    r"(\d{1,2})\s+(" + _MONTH_RE + r")\s+(\d{4})"
    r"(?:\s*[-–àa]\s*(\d{1,2})[:hH](\d{2}))?", re.IGNORECASE)
ARABIC_MONTHS = {
    "يناير": 1, "فبراير": 2, "مارس": 3, "أبريل": 4, "ابريل": 4, "ماي": 5,
    "يونيو": 6, "يوليوز": 7, "غشت": 8, "شتنبر": 9, "أكتوبر": 10,
    "اكتوبر": 10, "نونبر": 11, "دجنبر": 12,
}
_AR_MONTH_RE = "|".join(sorted(ARABIC_MONTHS, key=len, reverse=True))
_DATE_AR_RE = re.compile(
    r"(\d{1,2})\s+(" + _AR_MONTH_RE + r")\s+(\d{4})")
_DATE_NUM_RE = re.compile(
    r"(\d{4})[-/](\d{2})[-/](\d{2})(?:[T ](\d{2}):(\d{2}))?"
    r"|(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})(?:\s+(\d{1,2})[:hH](\d{2}))?")


def parse_date(text):
    """Parse a French ('12 janvier 2027 - 16:30') or numeric date.
    Returns ISO 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM:00' (local, as published),
    or None. Times are kept exactly as the source states them."""
    if not text:
        return None
    m = _DATE_FR_RE.search(text)
    if m:
        day, month, year = int(m.group(1)), FRENCH_MONTHS[m.group(2).lower()], int(m.group(3))
        if m.group(4):
            return f"{year:04d}-{month:02d}-{day:02d}T{int(m.group(4)):02d}:{m.group(5)}:00"
        return f"{year:04d}-{month:02d}-{day:02d}"
    m = _DATE_AR_RE.search(text)
    if m:
        day = int(m.group(1)); month = ARABIC_MONTHS[m.group(2)]; year = int(m.group(3))
        return f"{year:04d}-{month:02d}-{day:02d}"
    m = _DATE_NUM_RE.search(text)
    if m:
        if m.group(1):
            year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
            hh, mm = m.group(4), m.group(5)
        else:
            day, month, year = int(m.group(6)), int(m.group(7)), int(m.group(8))
            hh, mm = m.group(9), m.group(10)
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return None
        if hh:
            return f"{year:04d}-{month:02d}-{day:02d}T{int(hh):02d}:{mm}:00"
        return f"{year:04d}-{month:02d}-{day:02d}"
    return None


def date_part(iso):
    return (iso or "")[:10]


# --------------------------------------------------------------------------
# Generic listing parser (link/text based, no assumed CSS classes)
# --------------------------------------------------------------------------

# A detail link points at one announcement, not at a list/search/pagination
# page. Documented heuristic: the path mentions concours/annonce/emploi/
# recrutement AND (contains a numeric id, or detail/show/view/fiche), or the
# query carries an id-like parameter on such a path. PDF links are captured
# separately as pdf_url candidates, never as the detail link.
_DETAIL_PATH_RE = re.compile(
    r"/(concours|annonce|annonces|emploi|emplois|recrutement|offre|offres)"
    r"[^?#]*?(\d{2,}|detail|details|détail|show|view|fiche)", re.IGNORECASE)
_EXCLUDE_RE = re.compile(
    r"(concours-liste|liste|list|search|recherche|login|connexion|register|"
    r"inscription-compte|page=\d+|/fr/?$|/ar/?$)", re.IGNORECASE)
_GENERIC_LINK_TEXT = {
    "annonce", "détails", "details", "détail", "detail", "voir", "voir l'annonce",
    "plus de détails", "lire la suite", "consulter", "postuler", "المزيد",
    "التفاصيل", "عرض الإعلان", "الإعلان",
}
_CANCEL_RE = re.compile(
    r"(annulation|annulé|annulee|annulée|ألغيت|إلغاء|ملغاة|ملغي)", re.IGNORECASE)


class _ListingParser(html.parser.HTMLParser):
    """Collect an ordered stream of text chunks, headings and anchors."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.events = []        # ("text", str) | ("heading", str) | ("a", href, text)
        self._skip = 0          # inside script/style
        self._anchor = None     # [href, [text parts]]
        self._heading = None    # [text parts]

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            self._anchor = [href, []]
        elif tag in ("h1", "h2", "h3", "h4"):
            self._heading = []
        elif tag in ("br", "p", "div", "li", "tr", "article", "section"):
            self.events.append(("text", "\n"))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        elif tag == "a" and self._anchor is not None:
            href, parts = self._anchor
            self.events.append(("a", href, " ".join("".join(parts).split())))
            self._anchor = None
        elif tag in ("h1", "h2", "h3", "h4") and self._heading is not None:
            text = " ".join("".join(self._heading).split())
            if text:
                self.events.append(("heading", text))
            self._heading = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._anchor is not None:
            self._anchor[1].append(data)
        if self._heading is not None:
            self._heading.append(data)
            return  # heading event carries the text; avoid leaking it into
            # the previous card's segment before the heading boundary
        if data.strip():
            self.events.append(("text", data))


def _is_detail_link(href):
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
        return False
    if href.lower().split("?")[0].endswith(".pdf"):
        return False
    if _EXCLUDE_RE.search(href):
        return False
    return bool(_DETAIL_PATH_RE.search(href))


def _labelled(lines, labels):
    for line in lines:
        for label in labels:
            m = re.match(r"\s*" + label + r"\s*[:：]\s*(.+)", line, re.IGNORECASE)
            if m and m.group(1).strip():
                return m.group(1).strip()
    return None


def _extract_fields(card_text, title):
    """Pull structured fields out of one card's text. Missing -> None/[].
    Nothing is inferred beyond what the text literally states."""
    lines = [ln.strip() for ln in card_text.splitlines() if ln.strip()]
    joined = " ".join(lines)
    fields = {}

    m = re.search(r"(\d+)\s*(?:postes?|منصباً|منصبا|مناصب|منصب)\b", joined, re.IGNORECASE)
    fields["positions"] = int(m.group(1)) if m else None

    def dated(labels):
        for label in labels:
            m = re.search(label + r"[^0-9]{0,30}(.{0,40})", joined, re.IGNORECASE)
            if m:
                d = parse_date(m.group(1)) or parse_date(joined[m.start():m.start() + 90])
                if d:
                    return d
        return None

    fields["deadline"] = dated([
        r"limite de dépôt", r"date limite(?: de dépôt| de candidature)?",
        r"dernier délai", r"آخر أجل(?: لإيداع الترشيحات| للترشيح)?", r"أجل إيداع"])
    fields["exam_date"] = dated([
        r"date du concours", r"date de l['’]épreuve", r"تاريخ المباراة",
        r"تاريخ إجراء المباراة"])
    fields["published_at"] = dated([
        r"publié le", r"date de publication", r"تاريخ النشر"])

    fields["organization"] = _labelled(lines, [
        r"organisme", r"administration", r"établissement", r"المؤسسة", r"الجهة المنظمة"])
    if not fields["organization"]:
        # First line that is not the title and carries no known keyword is
        # usually the organisation name on emploi-public style cards.
        noise = re.compile(
            r"(postes?|limite|date|annonce|concours|pdf|détails|details|"
            r"منصب|أجل|المباراة)", re.IGNORECASE)
        for line in lines:
            if line != title and len(line) >= 3 and not noise.search(line) \
                    and not parse_date(line):
                fields["organization"] = line
                break

    fields["grade"] = _labelled(lines, [r"grade", r"الدرجة", r"الإطار"])
    scale = _labelled(lines, [r"échelle", r"echelle", r"السلم"])
    if scale:
        m = re.search(r"\d+", scale)
        fields["scale"] = int(m.group()) if m else None
    else:
        fields["scale"] = None
    fields["city"] = _labelled(lines, [r"ville", r"lieu", r"المدينة", r"مكان التعيين"])
    fields["region"] = _labelled(lines, [r"région", r"region", r"الجهة"])
    fields["cancelled"] = bool(_CANCEL_RE.search(joined))
    return fields


def parse_listing(html_text, base_url):
    """Parse one listing page into raw item dicts.

    Card segmentation (link/text based, no assumed CSS classes). On
    emploi-public style pages the fields precede a generic "Annonce" link
    at the end of the card, and the card begins with a heading; on other
    pages the title itself is the link at the start of the card. So:
    - if a heading sits between the previous detail link and this one,
      the card is heading..link (link-at-end layout);
    - else the card is link..next heading / next different detail link
      (title-link layout);
    - if the page has no headings at all, assume link-at-end and take the
      text since the previous detail link.
    A PDF link trailing the card (before the next heading/link) is kept as
    pdf_url. If the link text is generic ("Annonce", "Détails"...), the
    nearest preceding heading is the title.
    """
    parser = _ListingParser()
    parser.feed(html_text)
    events = parser.events
    heading_idxs = [i for i, ev in enumerate(events) if ev[0] == "heading"]

    # Index detail-link events, remembering the last heading before each.
    starts = []  # (event_index, href, link_text, last_heading, last_heading_idx)
    last_heading, last_heading_idx = None, None
    for i, ev in enumerate(events):
        if ev[0] == "heading":
            last_heading, last_heading_idx = ev[1], i
        elif ev[0] == "a" and _is_detail_link(ev[1]):
            starts.append((i, ev[1], ev[2], last_heading, last_heading_idx))

    items, seen = [], set()
    for n, (idx, href, link_text, heading, heading_idx) in enumerate(starts):
        prev_idx = starts[n - 1][0] if n else -1
        source_url = urllib.parse.urljoin(base_url, href)
        if heading_idx is not None and heading_idx > prev_idx:
            seg_start, seg_end = heading_idx, idx + 1
        elif not heading_idxs:
            seg_start, seg_end = prev_idx + 1, idx + 1
        else:
            seg_start = idx
            # A heading immediately wrapping this link repeats the link text;
            # it is this card's title, not the next card's boundary.
            ends = [h for h in heading_idxs
                    if h > idx and events[h][1] != link_text.strip()]
            ends += [s[0] for s in starts[n + 1:]
                     if clean_url(urllib.parse.urljoin(base_url, s[1]))
                     != clean_url(source_url)]
            seg_end = min(ends) if ends else len(events)
        chunks, pdf_url = [], None
        for ev in events[seg_start:seg_end]:
            if ev[0] in ("text", "heading"):
                chunks.append(ev[1])
            elif ev[0] == "a":
                if ev[2]:
                    chunks.append(ev[2])
                if ev[1].lower().split("?")[0].endswith(".pdf") and not pdf_url:
                    pdf_url = urllib.parse.urljoin(base_url, ev[1])
        if pdf_url is None:
            # Trailing PDF link right after the card (link-at-end layout).
            for ev in events[seg_end:]:
                if ev[0] == "heading" or (ev[0] == "a" and _is_detail_link(ev[1])):
                    break
                if ev[0] == "a" and ev[1].lower().split("?")[0].endswith(".pdf"):
                    pdf_url = urllib.parse.urljoin(base_url, ev[1])
                    break
        card_text = "\n".join(chunks)

        title = link_text.strip()
        if not title or title.lower() in _GENERIC_LINK_TEXT:
            title = (heading or "").strip()
        if clean_url(source_url) in seen:
            continue  # same announcement linked twice on the page
        seen.add(clean_url(source_url))

        fields = _extract_fields(card_text, title)
        items.append({
            "title": title or None,
            "source_url": source_url,
            "official_url": source_url,
            "pdf_url": pdf_url,
            **fields,
        })
    return items



# --------------------------------------------------------------------------
# Justice DRH parser (drh.justice.gov.ma/annonces/Default.aspx)
# Verified reachable 2026-12-29 while emploi-public.ma timed out from both
# the dev environment and GitHub Actions. Layout: div.post blocks with an
# h2.title, a div.entry (decision PDFs + registration links) and a div.meta
# carrying the publication date (DD-MM-YYYY) and a "more" detail link
# /annonces/annonce-<id>.aspx. The list mixes concours announcements with
# candidate lists, results and responsibility-post calls; only genuine
# recruitment concours are extracted, everything else is ignored (never
# published as a job). A single post may announce several concours, each
# with its own decision PDF, which becomes that item's source_url.
# --------------------------------------------------------------------------

_JUSTICE_SKIP_RE = re.compile(
    r"(اللوائح|لوائح|النتائج|الناجحين|المقبولين|قوائم الانتظار|مناصب المسؤولية|"
    r"شغل منصب|الكفاءة المهنية|مقابلة الانتقاء)")
_JUSTICE_SUB_RE = re.compile(r"مباراة لتوظيف\s+([^\n<]+)")


def _strip_tags(fragment):
    text = re.sub(r"<[^>]+>", "\n", fragment)
    import html as _html
    lines = [" ".join(ln.split()) for ln in _html.unescape(text).splitlines()]
    return [ln for ln in lines if ln]


def parse_justice_listing(html_text, base_url, max_posts=80):
    """Extract recruitment concours from the Justice DRH announcements list."""
    posts = re.split(r'<div class="post">', html_text)[1:max_posts + 1]
    items, seen = [], set()
    for post in posts:
        m = re.search(r'<h2 class="title">(.*?)</h2>', post, re.S)
        if not m:
            continue
        title = " ".join(_strip_tags(m.group(1)))
        if _JUSTICE_SKIP_RE.search(title):
            continue
        detail_m = re.search(r'href=[\'"]\s*(/annonces/annonce-\d+\.aspx)', post)
        detail_url = (urllib.parse.urljoin(base_url, detail_m.group(1))
                      if detail_m else None)
        date_m = re.search(r"(\d{2}-\d{2}-\d{4})", post)
        published = parse_date(date_m.group(1)) if date_m else None
        lines = _strip_tags(post)
        joined = "\n".join(lines)
        deadline = None
        dl = re.search(r"آخر أجل", joined)
        if dl:
            # The date may precede the label ("02 دجنبر 2026 آخر أجل")
            # or follow it; search a window on both sides.
            deadline = parse_date(joined[max(0, dl.start() - 60):dl.start() + 80])
        exam = None
        ex = re.search(r"(?:المقرر إجراؤها|تاريخ المباراة|يوم)\s+[^\n]{0,40}", joined)
        if ex:
            exam = parse_date(ex.group(0))
        pdfs = [urllib.parse.urljoin(base_url, u) for u in
                re.findall(r'href=[\'"]([^\'"]+\.pdf)[\'"]', post, re.I)]
        subs = [s.strip(" -–") for s in _JUSTICE_SUB_RE.findall(joined)]
        if subs:
            for i, sub in enumerate(subs):
                pdf_url = pdfs[i] if i < len(pdfs) else (pdfs[0] if pdfs else None)
                source_url = pdf_url or detail_url
                if not source_url or clean_url(source_url) in seen:
                    continue
                seen.add(clean_url(source_url))
                items.append({
                    "title": "مباراة لتوظيف " + sub,
                    "organization": "وزارة العدل",
                    "positions": None, "grade": None, "scale": None,
                    "city": None, "region": None,
                    "published_at": published, "deadline": deadline,
                    "exam_date": exam, "cancelled": bool(_CANCEL_RE.search(joined)),
                    "source_url": source_url,
                    "official_url": detail_url or source_url,
                    "pdf_url": pdf_url,
                })
        elif "مباراة" in title and "توظيف" in title and detail_url:
            if clean_url(detail_url) in seen:
                continue
            seen.add(clean_url(detail_url))
            pos = re.search(r"(\d+)\s*(?:منصباً|منصبا|مناصب|منصب)\b", joined)
            items.append({
                "title": title, "organization": "وزارة العدل",
                "positions": int(pos.group(1)) if pos else None,
                "grade": None, "scale": None, "city": None, "region": None,
                "published_at": published, "deadline": deadline,
                "exam_date": exam, "cancelled": bool(_CANCEL_RE.search(joined)),
                "source_url": detail_url, "official_url": detail_url,
                "pdf_url": pdfs[0] if pdfs else None,
            })
    return items


# --------------------------------------------------------------------------
# ANEF parser (Agence Nationale des Eaux et Forêts, anef.gov.ma/concours)
# Verified reachable 2026-12-29 from the dev environment (foreign IP) while
# emploi-public.ma and most ministry DRH portals timed out. The public
# concours page (explicitly Allow-ed in robots.txt) loads its table from a
# public JSON endpoint, /public/concours/data (DataTables format), which is
# not disallowed by robots.txt. Each record carries the avis title (with
# grade/scale/positions), the deadline ("date_limite_depot", DD/MM/YYYY),
# the exam date when communicated, and an "annonce" link to the official
# arrêté document. Nothing is guessed: "Non communiquée" stays None.
# --------------------------------------------------------------------------

def parse_anef_json(json_text, base_url):
    """Extract concours from the ANEF public DataTables JSON payload."""
    import html as _html
    try:
        payload = json.loads(json_text)
    except ValueError:
        return []
    records = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        return []
    listing_url = urllib.parse.urljoin(base_url, "/concours")
    items, seen = [], set()
    for rec in records:
        if not isinstance(rec, dict):
            continue
        title = " ".join(_html.unescape(str(rec.get("avis") or "")).split())
        if not title:
            continue
        annonce_html = str(rec.get("annonce") or "")
        href_m = re.search(r'href=["\']([^"\']+)["\']', annonce_html)
        annonce_url = (_html.unescape(href_m.group(1)) if href_m else None)
        if annonce_url:
            annonce_url = urllib.parse.urljoin(base_url, annonce_url)
        deadline = parse_date(re.sub(r"<[^>]+>", " ",
                                     str(rec.get("date_limite_depot") or "")))
        exam = parse_date(re.sub(r"<[^>]+>", " ",
                                 str(rec.get("date_concours") or "")))
        pos_m = re.search(r"\((\d+)\s*postes?\)", title, re.IGNORECASE)
        scale_m = re.search(r"[ée]chelle\s*(\d+)", title, re.IGNORECASE)
        grade_m = re.search(
            r":\s*(.+?)(?:\s*[-—]\s*[ée]chelle|\s*\(|\s*—|$)", title,
            re.IGNORECASE)
        source_url = annonce_url or (
            listing_url + "?annonce=" + stable_id(None, title, "ANEF", deadline))
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        items.append({
            "title": title,
            "organization": "الوكالة الوطنية للمياه والغابات (ANEF)",
            "positions": int(pos_m.group(1)) if pos_m else None,
            "grade": grade_m.group(1).strip() if grade_m else None,
            "scale": int(scale_m.group(1)) if scale_m else None,
            "city": None, "region": None,
            "published_at": None, "deadline": deadline,
            "exam_date": exam,
            "cancelled": bool(_CANCEL_RE.search(title)),
            "source_url": source_url,
            "official_url": listing_url,
            "pdf_url": annonce_url,
        })
    return items


# --------------------------------------------------------------------------
# OFPPT parser (recrutement.ofppt.ma/offres)
# Verified reachable 2026-12-29 from the dev environment (foreign IP);
# robots.txt on this subdomain is 404 (no published restriction). Listing
# cards carry title, reference and an explicit "Date d'expiration"
# (DD.MM.YYYY), newest first, 5 per page (?page=N). Only the first pages
# are fetched (see sources.json) so the 2753-offer archive is never crawled.
# Positions are not stated in the listing, so they stay None.
# --------------------------------------------------------------------------

def parse_ofppt_listing(html_text, base_url):
    """Extract offers from one OFPPT listing page."""
    import html as _html
    anchors = list(re.finditer(
        r'href=["\']([^"\']*/offre/(\d+))["\'][^>]*>(.*?)</a>',
        html_text, re.S | re.IGNORECASE))
    items, seen = [], set()
    for n, m in enumerate(anchors):
        offer_id = m.group(2)
        if offer_id in seen:
            continue  # title link + "Détails de l'offre" link share the id
        seen.add(offer_id)
        title = " ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", m.group(3))).split())
        title = re.sub(r"\(Expirée?\)\s*$", "", title).strip()
        if not title or title.lower().startswith("détails"):
            continue
        seg_end = anchors[n + 1].start() if n + 1 < len(anchors) else len(html_text)
        segment = " ".join(_html.unescape(re.sub(
            r"<[^>]+>", " ", html_text[m.end():seg_end])).split())
        deadline = None
        dl = re.search(r"Date d['’]expiration\s*:?\s*"
                       r"(\d{1,2}[./]\d{1,2}[./]\d{4})", segment, re.IGNORECASE)
        if dl:
            deadline = parse_date(dl.group(1))
        source_url = urllib.parse.urljoin(base_url, m.group(1))
        items.append({
            "title": title,
            "organization": "مكتب التكوين المهني وإنعاش الشغل (OFPPT)",
            "positions": None, "grade": None, "scale": None,
            "city": None, "region": None,
            "published_at": None, "deadline": deadline,
            "exam_date": None,
            "cancelled": bool(_CANCEL_RE.search(title)),
            "source_url": source_url, "official_url": source_url,
            "pdf_url": None,
        })
    return items


# --------------------------------------------------------------------------
# ABHSHOD parser (abhshod.ma/concours — Agence du Bassin Hydraulique de la
# Sakia El Hamra et Oued Eddahab)
# Verified reachable 2026-12-29; robots.txt disallows only /wp-admin/.
# Cards state "Date limite" (+ time), code, title, positions and exam date,
# with a "Voir le concours" link to the official emploi-public detail page.
# Result-list cards ("Résultat" / "Publication de la liste...") are skipped:
# only genuine open/announced concours are extracted. On 2026-12-29 the page
# honestly showed 0 open concours and 2 previous result cards.
# --------------------------------------------------------------------------

_ABHSHOD_SKIP_RE = re.compile(
    r"(résultat|publication de la liste|liste des (?:candidats|résultats)|"
    r"admis|retenus)", re.IGNORECASE)


def parse_abhshod_listing(html_text, base_url):
    """Extract concours cards from the ABHSHOD concours page."""
    import html as _html
    voir_links = [urllib.parse.urljoin(base_url, _html.unescape(h))
                  for h in re.findall(
                      r'href=["\']([^"\']+)["\'][^>]*>\s*Voir le concours',
                      html_text, re.IGNORECASE)]
    lines = _strip_tags(re.sub(
        r"<script.*?</script>|<style.*?</style>", "", html_text, flags=re.S))
    items, seen, card_no = [], set(), 0
    for i, line in enumerate(lines):
        if line.strip().lower() != "date limite":
            continue
        window = lines[i:i + 14]
        joined = "\n".join(window)
        deadline = parse_date(" ".join(window[1:3]))
        title = None
        for ln in window[1:]:
            if len(ln) > 25 and not re.match(
                    r"(date|code|postes|voir|résultat|\d)", ln, re.IGNORECASE):
                title = ln
                break
        source_url = (voir_links[card_no] if card_no < len(voir_links)
                      else urllib.parse.urljoin(base_url, "/concours/"))
        card_no += 1
        if not title or _ABHSHOD_SKIP_RE.search(title) \
                or _ABHSHOD_SKIP_RE.search(joined.split(title)[0]):
            continue
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        pos_m = re.search(r"(\d+)[ \t]*postes?\b", joined, re.IGNORECASE)
        scale_m = re.search(r"[ée]chelle\s*(\d+)", title, re.IGNORECASE)
        exam = None
        ex = re.search(r"Date du concours\s*\n?\s*(.+)", joined, re.IGNORECASE)
        if ex:
            exam = parse_date(ex.group(1))
        items.append({
            "title": title,
            "organization": "وكالة الحوض المائي للساقية الحمراء ووادي الذهب (ABHSHOD)",
            "positions": int(pos_m.group(1)) if pos_m else None,
            "grade": None,
            "scale": int(scale_m.group(1)) if scale_m else None,
            "city": None, "region": None,
            "published_at": None, "deadline": deadline,
            "exam_date": exam,
            "cancelled": bool(_CANCEL_RE.search(title)),
            "source_url": source_url, "official_url": source_url,
            "pdf_url": None,
        })
    return items



# --------------------------------------------------------------------------
# Round-2 sources (verified live 2026-12-29 from the dev environment).
# Same rules everywhere: official source only, nothing guessed, items
# without a documented deadline go to review unpublished, responsibility
# posts and internal-only calls are skipped (site scope is concours).
# --------------------------------------------------------------------------

_RESPONSIBILITY_RE = re.compile(
    r"(chefs? d[eu] (?:service|département|division)|directeur|responsable de|"
    r"مناصب المسؤولية|شغل منصب|رئيس (?:قسم|مصلحة|مقاطعة))", re.IGNORECASE)


def _job(title, organization, source_url, deadline=None, positions=None,
         published_at=None, exam_date=None, official_url=None, pdf_url=None,
         grade=None, scale=None, city=None, detail_url=None,
         specialties=None):
    item = {
        "title": title, "organization": organization,
        "positions": positions, "grade": grade, "scale": scale,
        "specialties": specialties or [],
        "city": city, "region": None, "published_at": published_at,
        "deadline": deadline, "exam_date": exam_date,
        "cancelled": bool(_CANCEL_RE.search(title or "")),
        "source_url": source_url,
        "official_url": official_url or source_url, "pdf_url": pdf_url,
    }
    if detail_url:
        item["_detail_url"] = detail_url
    return item


def _text_lines(html_text):
    cleaned = re.sub(r"<script.*?</script>|<style.*?</style>", "",
                     html_text, flags=re.S | re.IGNORECASE)
    return _strip_tags(cleaned)


def _table_rows(html_text):
    """Yield (cells, links) for each <tr> with at least 2 cells."""
    import html as _html
    cleaned = re.sub(r"<script.*?</script>|<style.*?</style>", "",
                     html_text, flags=re.S | re.IGNORECASE)
    for tr in re.findall(r"<tr.*?</tr>", cleaned, re.S | re.IGNORECASE):
        cells = [" ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", c)).split())
            for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr,
                                re.S | re.IGNORECASE)]
        links = [_html.unescape(h) for h in
                 re.findall(r'href=["\']([^"\']+)', tr, re.IGNORECASE)]
        if len(cells) >= 2:
            yield cells, links


def _scale_of(title):
    m = re.search(r"[ée]chelle\s*(\d+)", title or "", re.IGNORECASE)
    return int(m.group(1)) if m else None


# --- AUKH: Agence Urbaine de Khemisset, public JSON of its own site -------
# https://aukh.gov.ma/offres-d-emploi/ loads /pagedata/offresemp/ (robots
# has no Disallow). Records: poste, date, date_finale, nbr_postes,
# fichiers[] (official PDFs). Live 2026-12-29: 7 items, 2 active.

def parse_aukh_json(json_text, base_url):
    try:
        payload = json.loads(json_text)
    except ValueError:
        return []
    records = ((payload.get("emploi") or {}).get("Offre d'Emploi")
               if isinstance(payload, dict) else None)
    if not isinstance(records, list):
        return []
    listing_url = urllib.parse.urljoin(base_url, "/offres-d-emploi/")
    items, seen = [], set()
    for rec in records:
        if not isinstance(rec, dict):
            continue
        title = " ".join(str(rec.get("poste") or "").split()).strip(" -")
        if not title or _RESPONSIBILITY_RE.search(title):
            continue
        files = [urllib.parse.urljoin(base_url, f)
                 for f in (rec.get("fichiers") or []) if f]
        deadline = parse_date(str(rec.get("date_finale") or ""))
        source_url = files[0] if files else (
            listing_url + "?annonce=" + stable_id(None, title, "AUKH", deadline))
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        try:
            positions = int(str(rec.get("nbr_postes")).strip())
        except (TypeError, ValueError):
            positions = None
        items.append(_job(
            title, "الوكالة الحضرية للخميسات (AUKH)", source_url,
            deadline=deadline, positions=positions,
            published_at=parse_date(str(rec.get("date") or "")),
            official_url=listing_url, pdf_url=files[0] if files else None))
    return items


# --- ANP: Agence Nationale des Ports, SharePoint list JSON ----------------
# The public site (Angular/SharePoint, no robots.txt) loads its offers
# from /Fra/_api/web/lists/GetByTitle('OffresEmplois')/items. Fields:
# Title, DatePublication, DelaiDepot, DateConcours, NbPoste,
# EtapeActuelle. Only the latest page (top=10, newest first) is fetched.
# Live 2026-12-29: 1 active (Cadre Financier, deadline 2026-12-31).

def parse_anp_json(json_text, base_url):
    try:
        payload = json.loads(json_text)
    except ValueError:
        return []
    records = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        return []
    listing_url = urllib.parse.urljoin(base_url, "/Fra/Pages/OffresEmplois.aspx")
    items, seen = [], set()
    for rec in records:
        if not isinstance(rec, dict):
            continue
        title = " ".join(str(rec.get("Title") or "").split())
        if not title or _RESPONSIBILITY_RE.search(title):
            continue
        deadline = parse_date(str(rec.get("DelaiDepot") or ""))
        source_url = listing_url + "?annonce=anp-" + str(rec.get("Id") or stable_id(
            None, title, "ANP", deadline))
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        try:
            positions = int(float(rec.get("NbPoste")))
        except (TypeError, ValueError):
            positions = None
        items.append(_job(
            title, "الوكالة الوطنية للموانئ (ANP)", source_url,
            deadline=deadline, positions=positions,
            published_at=parse_date(str(rec.get("DatePublication") or "")),
            exam_date=parse_date(str(rec.get("DateConcours") or "")),
            official_url=listing_url))
    return items


# --- eTalent listings (ADM: adm.etalent.ma/offres) -------------------------
# Server-rendered cards: title link /offre/{id}, reference, explicit
# "Date d'expiration: DD.MM.YYYY" in the listing. Live 2026-12-29:
# 1 active offer (deadline 2027-01-12).

def parse_etalent_listing(html_text, base_url, organization):
    import html as _html
    anchors = list(re.finditer(
        r'href=["\']([^"\']*/offre/(\d+))["\'][^>]*>(.*?)</a>',
        html_text, re.S | re.IGNORECASE))
    items, seen = [], set()
    for n, m in enumerate(anchors):
        if m.group(2) in seen:
            continue
        title = " ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", m.group(3))).split())
        if not title or title.lower().startswith("détails"):
            continue
        seen.add(m.group(2))
        seg_end = anchors[n + 1].start() if n + 1 < len(anchors) else len(html_text)
        segment = " ".join(_html.unescape(re.sub(
            r"<[^>]+>", " ", html_text[m.end():seg_end])).split())
        dl = re.search(r"Date d['’]expiration\s*:?\s*"
                       r"(\d{1,2}[./]\d{1,2}[./]\d{4})", segment, re.IGNORECASE)
        items.append(_job(
            title, organization,
            urllib.parse.urljoin(base_url, m.group(1)),
            deadline=parse_date(dl.group(1)) if dl else None))
    return items


# --- ABHT: Agence du Bassin Hydraulique du Tensift -------------------------
# WordPress table /e-service/recrutements/: Poste | Délai dépôt |
# Date d'examen | Avis... Live 2026-12-29: 10 rows, 0 active.

def parse_abht_listing(html_text, base_url):
    listing_url = urllib.parse.urljoin(base_url, "/e-service/recrutements/")
    items, seen = [], set()
    for cells, links in _table_rows(html_text):
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        title, deadline = cells[1], parse_date(cells[2])
        if not title or _RESPONSIBILITY_RE.search(title):
            continue
        source_url = listing_url + "?annonce=abht-" + cells[0]
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        pos_m = re.match(r"(\d+)\s+", title)
        pdfs = [urllib.parse.urljoin(base_url, h) for h in links
                if h.lower().endswith(".pdf")]
        items.append(_job(
            title, "وكالة الحوض المائي لتانسيفت (ABHT)", source_url,
            deadline=deadline,
            positions=int(pos_m.group(1)) if pos_m else None,
            exam_date=parse_date(cells[3]), official_url=listing_url,
            pdf_url=pdfs[0] if pdfs else None, scale=_scale_of(title)))
    return items


# --- AUC: Agence Urbaine de Casablanca --------------------------------------
# Table /recrutement/offres-demploi/: Référence | Concours | Fiches |
# Date Limite (YYYY/MM/DD) | Nombre de Postes | Statut. Rows of one
# campaign share the same avis PDF, so identity anchors on the listing.
# Live 2026-12-29: 8 rows, all closed (deadline 2026-09-14), 0 active.

def parse_auc_listing(html_text, base_url):
    listing_url = urllib.parse.urljoin(base_url, "/recrutement/offres-demploi/")
    items, seen = [], set()
    for cells, links in _table_rows(html_text):
        # Second table on the page lists oral/results dates, not deadlines:
        # only rows whose positions cell says "N Poste(s)" are announcements.
        if (len(cells) < 5 or not re.match(r"RA\s*\d+/\d{4}", cells[0])
                or "poste" not in cells[4].lower()):
            continue
        title, deadline = cells[1], parse_date(cells[3])
        if not title or _RESPONSIBILITY_RE.search(title):
            continue
        source_url = listing_url + "?annonce=" + stable_id(
            None, cells[0] + title, "AUC", deadline)
        if clean_url(source_url) in seen:
            continue
        seen.add(clean_url(source_url))
        pos_m = re.search(r"(\d+)\s*Postes?", cells[4], re.IGNORECASE)
        pdfs = [urllib.parse.urljoin(base_url, h) for h in links
                if h.lower().endswith(".pdf")]
        items.append(_job(
            title, "الوكالة الحضرية للدار البيضاء (AUC)", source_url,
            deadline=deadline,
            positions=int(pos_m.group(1)) if pos_m else None,
            official_url=listing_url, pdf_url=pdfs[0] if pdfs else None))
    return items


# --- ORMVA Haouz: recruitment cards on the homepage -------------------------
# Cards (duplicated desktop/mobile, deduped by code): C41843/26 | title |
# status | org | positions | Nombre de postes | deadline | Date limite,
# with an official emploi-public detail link. Live 2026-12-29: 3 cards,
# all closed (deadline 2026-05-26), 0 active. Homepage is heavy (~240 KB)
# but fetched once per run.

def parse_haouz_listing(html_text, base_url):
    import html as _html
    detail_links = [urllib.parse.urljoin(base_url, _html.unescape(h))
                    for h in re.findall(
                        r'href=["\']([^"\']*emploi-public\.ma/fr/concours/'
                        r'details/[^"\']+)["\']', html_text, re.IGNORECASE)]
    lines = _text_lines(html_text)
    items, seen = [], set()
    for i, line in enumerate(lines):
        if not re.match(r"C\d+/\d{2}$", line) or line in seen:
            continue
        window = lines[i:i + 12]
        title = window[1] if len(window) > 1 else None
        if not title or _RESPONSIBILITY_RE.search(title):
            continue
        # The detailed (mobile) copy carries positions + deadline.
        positions = deadline = None
        for j in range(i, min(i + 30, len(lines) - 1)):
            if lines[j].lower().startswith("nombre de postes") and j > i:
                if lines[j - 1].isdigit():
                    positions = int(lines[j - 1])
            if lines[j].lower().startswith("date limite"):
                deadline = parse_date(lines[j - 1]) if j > i else None
                break
        seen.add(line)
        idx = len(items)
        source_url = (detail_links[idx] if idx < len(detail_links)
                      else urllib.parse.urljoin(base_url, "/") + "?annonce=" + line)
        items.append(_job(
            title, "المكتب الجهوي للاستثمار الفلاحي للحوز (ORMVA Haouz)",
            source_url, deadline=deadline, positions=positions,
            official_url=source_url, scale=_scale_of(title)))
    return items


# --- Detail-enriched sources: deadline lives on the detail page ------------
# Listing parsers return items with _detail_url and deadline=None;
# fetch_source then fetches each detail page (bounded, robots-checked,
# crawl-delay respected) and parse_detail_page fills the fields.

def parse_alomrane_listing(html_text, base_url):
    """Groupe Al Omrane offers list; first page only (the 'Afficher plus'
    pagination mechanism is unverified, so we never guess it)."""
    import html as _html
    items, seen = [], set()
    for href, txt in re.findall(
            r'href=["\'](/Carrieres/[^"\']+)["\'][^>]*>(.*?)</a>',
            html_text, re.S | re.IGNORECASE):
        url = urllib.parse.urljoin(base_url, _html.unescape(href))
        if clean_url(url) in seen:
            continue
        seen.add(clean_url(url))
        slug_title = href.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
        items.append(_job(
            slug_title, "مجموعة العمران (Al Omrane)", url, detail_url=url))
    return items


def parse_ammc_listing(html_text, base_url):
    """AMMC offers list. Internal-only calls, responsibility posts and
    expired-labelled offers are skipped; the rest are detail-enriched."""
    import html as _html
    items, seen = [], set()
    for href, txt in re.findall(
            r'href=["\'](/fr/carrieres/appel-candidature[^"\']*)["\'][^>]*>'
            r'(.*?)</a>', html_text, re.S | re.IGNORECASE):
        title = " ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", txt)).split())
        url = urllib.parse.urljoin(base_url, _html.unescape(href))
        if not title or clean_url(url) in seen:
            continue
        if ("interne" in title.lower() or "expiré" in title.lower()
                or _RESPONSIBILITY_RE.search(title)):
            continue
        seen.add(clean_url(url))
        items.append(_job(
            title, "الهيئة المغربية لسوق الرساميل (AMMC)", url,
            detail_url=url))
    return items


def parse_bam_listing(html_text, base_url):
    """Bank Al-Maghrib CSOD careers list (robots: Crawl-delay 10)."""
    import html as _html
    items, seen = [], set()
    for href, _jid, txt in re.findall(
            r'href=["\']([^"\']*JobDetails\.aspx\?id=(\d+)[^"\']*)["\'][^>]*>'
            r'(.*?)</a>', html_text, re.S | re.IGNORECASE):
        if href and m_id(href) in seen:
            continue
        title = " ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", txt)).split())
        if not title:
            continue
        seen.add(m_id(href))
        url = urllib.parse.urljoin(base_url, _html.unescape(href))
        items.append(_job(
            title, "بنك المغرب (Bank Al-Maghrib)", url, detail_url=url))
    return items


def m_id(href):
    m = re.search(r"id=(\d+)", href)
    return m.group(1) if m else href


# --------------------------------------------------------------------------
# GST Fès-Meknès parser (recrutement.gst-fm.ma public API)
# Verified reachable 2026-12-29: the official application platform loads
# its sessions from GET /gestRecrutBackend/api/concour (JSON, robots 404 =
# no published restriction; main site gst-fm.ma robots Allow: /). Each
# session carries structured debut/fin_validite and listCadre with
# specialties; positions per cadre are NOT in the API, so they stay None
# (the scanned PDF avis is never relied on). Test/empty sessions skipped.
# fin_validite is taken as written (official deadline 16:30 Morocco time;
# the +00:00 suffix is not converted).
# --------------------------------------------------------------------------

def parse_gstfm_json(json_text, base_url):
    """One item per cadre of each non-test session with cadres."""
    try:
        payload = json.loads(json_text)
    except ValueError:
        return []
    if not isinstance(payload, list):
        return []
    items = []
    for session in payload:
        if not isinstance(session, dict):
            continue
        title_s = " ".join(str(session.get("intitule") or "").split())
        cadres = session.get("listCadre") or []
        if not title_s or not cadres or "test" in title_s.lower():
            continue
        deadline = parse_date(str(session.get("fin_validite") or "")[:16]
                              .replace("T", " "))
        published = parse_date(str(session.get("debut_validite") or "")[:10])
        exam = None
        m = re.search(r"session du\s*(\d{1,2})[-/](\d{1,2})[-/](\d{4})",
                      title_s, re.IGNORECASE)
        if m:
            exam = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
        for cadre in cadres:
            if not isinstance(cadre, dict):
                continue
            cadre_name = " ".join(str(cadre.get("cadre") or "").split())
            if not cadre_name:
                continue
            specialties = [
                " ".join(str(s.get("specialite") or "").split())
                for s in (cadre.get("listSpecialites") or [])
                if isinstance(s, dict) and str(s.get("specialite") or "").strip()
            ]
            url = (urllib.parse.urljoin(base_url, "/")
                   + f"?annonce=gstfm-{session.get('idConcour')}"
                   f"-{cadre.get('id_cadre')}")
            items.append(_job(
                f"{title_s} — {cadre_name}",
                "المجموعة الصحية الترابية فاس-مكناس (GST)",
                url, deadline=deadline, published_at=published,
                exam_date=exam, grade=cadre_name,
                official_url="https://gst-fm.ma/annonces/",
                specialties=specialties))
    return items


# --------------------------------------------------------------------------
# Ministère de l'Industrie et du Commerce parser (mcinet.gov.ma)
# Verified reachable 2026-12-29: the emplois page lists regular blocks
# (h3 title + "Date limite de dépôt" with <time datetime> + PDF links).
# Only "concours de recrutement" blocks are kept; responsibility posts
# and EAP calls are skipped like other sources. Grade/positions detail
# lives only in a scanned PDF, so one grouped item is published with the
# official title and PDF link, nothing invented. Note: robots.txt is
# answered by the WAF with a "Request Rejected" body (HTTP 200) — same
# documented situation as Douane; fetching stays low-rate on public
# pages and stops hard on 403/429 (fetch_with_retries).
# --------------------------------------------------------------------------

def parse_mcinet_listing(html_text, base_url):
    """Grouped concours blocks from the MCINET emplois page."""
    import html as _html
    items, seen = [], set()
    blocks = re.split(r"<h3[^>]*>", html_text, flags=re.IGNORECASE)[1:]
    for block in blocks:
        title_m = re.match(r"(.*?)</h3>", block, re.S | re.IGNORECASE)
        if not title_m:
            continue
        title = " ".join(_html.unescape(
            re.sub(r"<[^>]+>", " ", title_m.group(1))).split())
        if "concours de recrutement" not in title.lower():
            continue
        time_m = re.search(
            r'Date limite de dépôt.*?datetime="(\d{4}-\d{2}-\d{2})T'
            r'(\d{2}:\d{2})', block, re.S | re.IGNORECASE)
        deadline = (f"{time_m.group(1)}T{time_m.group(2)}:00"
                    if time_m else None)
        pdf_m = re.search(r'href=["\']([^"\']+\.pdf)["\']', block,
                          re.IGNORECASE)
        pdf_url = (urllib.parse.urljoin(base_url, _html.unescape(pdf_m.group(1)))
                   if pdf_m else None)
        listing = urllib.parse.urljoin(
            base_url, "/fr/emplois-et-candidatures-aux-postes-de-responsabilite")
        url = listing + "?annonce=" + stable_id(None, title, "MCINET", deadline)
        if clean_url(url) in seen:
            continue
        seen.add(clean_url(url))
        items.append(_job(
            title, "وزارة الصناعة والتجارة", url, deadline=deadline,
            official_url=listing, pdf_url=pdf_url))
    return items


_DETAIL_DEADLINE_RES = [
    re.compile(r"dernier délai de réception des candidatures est fixé au\s*"
               r"(\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE),
    re.compile(r"Date limite de dépôt des candidatures\s*\n?\s*"
               r"(\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE),
    re.compile(r"Date limite de candidature\s*:\s*"
               r"(\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE),
]


def parse_detail_page(parser_name, html_text, item):
    """Fill deadline/positions/published/title from a detail page.
    Only labelled, explicit values are taken; anything else stays None."""
    import html as _html
    lines = _text_lines(html_text)
    joined = "\n".join(lines)
    for rx in _DETAIL_DEADLINE_RES:
        m = rx.search(joined)
        if m:
            item["deadline"] = parse_date(m.group(1))
            break
    m = re.search(r"Nombre de postes\s*\n?\s*(\d+)", joined, re.IGNORECASE)
    if m:
        item["positions"] = int(m.group(1))
    m = re.search(r"Date de publication\s*\n?\s*(\d{1,2}/\d{1,2}/\d{4})",
                  joined, re.IGNORECASE)
    if m:
        item["published_at"] = parse_date(m.group(1))
    if parser_name == "alomrane":
        # Detail title is the authoritative wording (listing has slugs).
        for line in lines:
            if "AVIS DE RECRUTEMENT" in line.upper() and len(line) > 25:
                item["title"] = re.sub(r"^Groupe AL OMRANE\s*-\s*", "",
                                       line.split("|")[0].strip(),
                                       flags=re.IGNORECASE)
                pos = re.search(r"\((\d+)\)", item["title"])
                if pos and item.get("positions") is None:
                    item["positions"] = int(pos.group(1))
                break
    if parser_name == "bam":
        m = re.search(r"(\d+)\s+[A-ZÀ-Þ][^\n]{5,80}\(H/F\)", joined)
        if m and item.get("positions") is None:
            item["positions"] = int(m.group(1))
        m = re.search(r"basé\(s\) à\s*([A-ZÀ-Þ][A-ZÀ-Þ \-]+)", joined)
        if m:
            item["city"] = m.group(1).strip().title()
    pdfs = [h for h in re.findall(r'href=["\']([^"\']+\.pdf)["\']',
                                  html_text, re.IGNORECASE)]
    if pdfs and not item.get("pdf_url"):
        item["pdf_url"] = urllib.parse.urljoin(item["source_url"],
                                               _html.unescape(pdfs[0]))
    return item


# --------------------------------------------------------------------------
# Job schema / merging
# --------------------------------------------------------------------------

JOB_FIELDS = [
    "id", "slug", "title", "organization", "positions", "grade", "scale",
    "specialties", "diplomas", "conditions", "age_min", "age_max", "city",
    "region", "sector", "category", "published_at", "deadline", "exam_date",
    "documents", "apply_method", "official_url", "pdf_url", "source_url",
    "source_name", "source_note", "status", "first_seen_at", "last_seen_at",
    "last_verified_at", "history",
]
_LIST_FIELDS = {"specialties", "diplomas", "documents", "history"}


def blank_job():
    return {f: ([] if f in _LIST_FIELDS else None) for f in JOB_FIELDS}


def is_publishable(raw):
    """Essential fields only. Anything missing goes to review, unpublished."""
    return bool(raw.get("title") and raw.get("deadline") and raw.get("source_url"))


def merge_jobs(existing_jobs, raw_items, source_meta, seen_at):
    """Merge freshly seen raw items into existing jobs.

    Returns (jobs, review_items, stats). Existing jobs not seen this run are
    kept untouched except expiry-by-deadline. Changes to deadline / title /
    positions / cancellation are recorded in history[].
    """
    by_id = {j["id"]: j for j in existing_jobs}
    used_slugs = {j["slug"] for j in existing_jobs}
    review, stats = [], {"new": 0, "updated": 0, "cancelled": 0, "review": 0}
    today = seen_at[:10]

    for raw in raw_items:
        if not is_publishable(raw):
            review.append({
                "reason": "missing essential field(s): " + ", ".join(
                    f for f in ("title", "deadline", "source_url") if not raw.get(f)),
                "source_name": source_meta.get("source_name"),
                "seen_at": seen_at,
                "raw": {k: raw.get(k) for k in
                        ("title", "organization", "positions", "deadline",
                         "exam_date", "source_url", "pdf_url")},
            })
            stats["review"] += 1
            continue

        if raw.get("identity_key"):
            # Source URL is shared (e.g. a category list page), so identity
            # comes from title+organisation+deadline instead of the URL.
            jid = stable_id(None, raw["identity_key"])
        else:
            jid = stable_id(raw["source_url"], raw.get("title"),
                            raw.get("organization"), raw.get("deadline"))
        job = by_id.get(jid)
        if job is None:
            job = blank_job()
            job.update({
                "id": jid,
                "status": "active",
                "first_seen_at": seen_at,
                "history": [{"at": seen_at, "type": "first_seen",
                             "old": None, "new": raw.get("deadline")}],
            })
            slug = slugify(raw["title"])
            if slug in used_slugs:
                slug = slugify(raw["title"], fallback_hash=jid)
            job["slug"] = slug
            used_slugs.add(slug)
            by_id[jid] = job
            stats["new"] += 1
        else:
            stats["updated"] += 1

        # Record meaningful changes before overwriting.
        for field, change_type in (("deadline", "deadline_changed"),
                                   ("title", "title_changed"),
                                   ("positions", "positions_changed")):
            if raw.get(field) is not None and job.get(field) not in (None, raw[field]):
                job["history"].append({
                    "at": seen_at, "type": change_type,
                    "old": job[field], "new": raw[field]})
        if raw.get("cancelled") and job.get("status") != "cancelled":
            job["history"].append({
                "at": seen_at, "type": "cancelled",
                "old": job.get("status"), "new": "cancelled"})
            job["status"] = "cancelled"
            stats["cancelled"] += 1

        for field in ("title", "organization", "positions", "grade", "scale",
                      "specialties", "city", "region", "published_at",
                      "deadline", "exam_date", "official_url", "pdf_url",
                      "source_url", "source_note", "apply_method"):
            if raw.get(field) is not None:
                job[field] = raw[field]
        job["sector"] = source_meta.get("sector") or job.get("sector")
        job["category"] = source_meta.get("category") or job.get("category")
        job["source_name"] = source_meta.get("source_name") or job.get("source_name")
        job["last_seen_at"] = seen_at
        job["last_verified_at"] = seen_at
        if job["status"] == "expired" and date_part(job["deadline"]) >= today:
            # Deadline was extended past today: reactivate, with history.
            job["history"].append({"at": seen_at, "type": "reactivated",
                                   "old": "expired", "new": "active"})
            job["status"] = "active"

    # Expiry is a fact of the calendar, applied even to unseen jobs; jobs are
    # archived (status=expired), never deleted immediately.
    for job in by_id.values():
        if job.get("status") == "active" and job.get("deadline") \
                and date_part(job["deadline"]) < today:
            job["status"] = "expired"
            job["history"].append({"at": seen_at, "type": "expired",
                                   "old": "active", "new": "expired"})

    jobs = sorted(by_id.values(),
                  key=lambda j: (j.get("status") != "active",
                                 j.get("deadline") or "9999", j.get("title") or ""))
    # Keep a stable field order in the output file.
    jobs = [{f: j.get(f) for f in JOB_FIELDS} for j in jobs]
    return jobs, review, stats


# --------------------------------------------------------------------------
# Fetching (polite, bounded, robots-aware)
# --------------------------------------------------------------------------

class FetchError(Exception):
    pass


def http_get(url, timeout=TIMEOUT_S, accept=None):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": accept or "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Language": "fr,ar;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def fetch_with_retries(url, delay_s, state, accept=None):
    """GET with >=delay between requests, limited retries + backoff.
    403/429 are a hard stop for the source (no retry, no circumvention)."""
    last_err = None
    for attempt in range(MAX_RETRIES + 1):
        wait = delay_s - (time.monotonic() - state.get("last_request", 0))
        if state.get("last_request") and wait > 0:
            time.sleep(wait)
        state["last_request"] = time.monotonic()
        try:
            return http_get(url, accept=accept)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise FetchError(f"HTTP {e.code} (blocked/rate-limited; stopping source)")
            if e.code < 500:
                raise FetchError(f"HTTP {e.code}")
            last_err = FetchError(f"HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = FetchError(f"{type(e).__name__}: {getattr(e, 'reason', e)}")
        if attempt < MAX_RETRIES:
            time.sleep(2 * (attempt + 1))  # backoff 2s, 4s
    raise last_err or FetchError("fetch failed")


def check_robots(source, delay_s, state):
    """Return (robot_parser_or_None, status_string).
    See module docstring for the unreachable-robots decision."""
    robots_url = source.get("robots_url")
    if not robots_url:
        return None, "not_configured"
    try:
        text = fetch_with_retries(robots_url, delay_s, state)
    except FetchError as e:
        if "HTTP 404" in str(e):
            return None, "absent_404_no_restrictions"
        return None, f"unreachable ({e}); proceeding cautiously on public pages only"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp, "fetched_and_respected"


def fetch_source(source, max_pages, delay_s):
    """Fetch all categories of one source. Returns (raw_items_with_meta, info).
    Raises FetchError only if every category failed."""
    state = {}
    delay_s = max(delay_s, float(source.get("delay_s") or 0))
    rp, robots_status = check_robots(source, delay_s, state)
    if rp is not None:
        crawl_delay = rp.crawl_delay(USER_AGENT)
        if crawl_delay:
            delay_s = max(delay_s, float(crawl_delay))
    items, errors, pages_fetched = [], [], 0
    for category in source.get("categories", []):
        seen_ids = set()
        cat_pages = min(max_pages, int(category.get("pages") or max_pages))
        for page in range(1, cat_pages + 1):
            url = category["url_template"].format(page=page)
            if rp is not None and not rp.can_fetch(USER_AGENT, url):
                errors.append(f"{category['id']}: disallowed by robots.txt")
                break
            try:
                html_text = fetch_with_retries(url, delay_s, state,
                                              accept=source.get("accept"))
            except FetchError as e:
                errors.append(f"{category['id']} p{page}: {e}")
                break
            pages_fetched += 1
            parser_name = source.get("parser")
            base = source.get("base_url") or url
            if parser_name == "justice_drh":
                page_items = parse_justice_listing(html_text, base)
            elif parser_name == "anef_json":
                page_items = parse_anef_json(html_text, base)
            elif parser_name == "ofppt":
                page_items = parse_ofppt_listing(html_text, base)
            elif parser_name == "abhshod":
                page_items = parse_abhshod_listing(html_text, base)
            elif parser_name == "aukh_json":
                page_items = parse_aukh_json(html_text, base)
            elif parser_name == "anp_json":
                page_items = parse_anp_json(html_text, base)
            elif parser_name == "etalent_adm":
                page_items = parse_etalent_listing(
                    html_text, base,
                    "الشركة الوطنية للطرق السيارة بالمغرب (ADM)")
            elif parser_name == "abht":
                page_items = parse_abht_listing(html_text, base)
            elif parser_name == "auc":
                page_items = parse_auc_listing(html_text, base)
            elif parser_name == "ormva_haouz":
                page_items = parse_haouz_listing(html_text, base)
            elif parser_name == "alomrane":
                page_items = parse_alomrane_listing(html_text, base)
            elif parser_name == "ammc":
                page_items = parse_ammc_listing(html_text, base)
            elif parser_name == "bam_csod":
                page_items = parse_bam_listing(html_text, base)
            elif parser_name == "gstfm_json":
                page_items = parse_gstfm_json(html_text, base)
            elif parser_name == "mcinet":
                page_items = parse_mcinet_listing(html_text, base)
            else:
                page_items = parse_listing(html_text, base)
            new_items = []
            for it in page_items:
                key = clean_url(it["source_url"])
                if key not in seen_ids:
                    seen_ids.add(key)
                    it["_meta"] = {
                        "source_name": source.get("source_name"),
                        "sector": category.get("sector"),
                        "category": category.get("label") or category.get("id"),
                    }
                    new_items.append(it)
            items.extend(new_items)
            if not new_items:
                break  # empty / repeated page: stop paginating this category
    # Detail enrichment: deadline documented only on detail pages.
    # Bounded (max_details), robots-checked, same polite delay; a failed
    # detail leaves the item deadline-less, i.e. unpublished in review.
    max_details = int(source.get("max_details") or 10)
    details_fetched = 0
    for it in items:
        detail_url = it.pop("_detail_url", None)
        if not detail_url or it.get("deadline"):
            continue
        if details_fetched >= max_details:
            continue
        if rp is not None and not rp.can_fetch(USER_AGENT, detail_url):
            errors.append(f"detail disallowed by robots.txt: {detail_url}")
            continue
        try:
            detail_html = fetch_with_retries(detail_url, delay_s, state)
        except FetchError as e:
            errors.append(f"detail {detail_url}: {e}")
            continue
        details_fetched += 1
        pages_fetched += 1
        parse_detail_page(source.get("parser"), detail_html, it)
    info = {"robots": robots_status, "pages_fetched": pages_fetched,
            "items_found": len(items), "errors": errors}
    if pages_fetched == 0 and errors:
        raise FetchError("; ".join(errors))
    return items, info


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def run(args):
    sources = load_json(SOURCES_PATH, {"sources": []}).get("sources", [])
    existing = load_json(JOBS_PATH, {"updated_at": None, "jobs": []})
    jobs = existing.get("jobs", [])
    prev_status = load_json(STATUS_PATH, {"sources": {}})
    status = {"updated_at": now_iso(), "sources": dict(prev_status.get("sources", {}))}
    all_review, any_success = [], False

    for source in sources:
        name = source.get("name")
        if not source.get("enabled"):
            status["sources"][name] = {"enabled": False,
                                       "note": "disabled; not fetched"}
            continue
        if args.source and args.source != name:
            continue
        entry = status["sources"].get(name, {})
        entry["enabled"] = True
        entry["last_attempt_at"] = now_iso()
        try:
            items, info = fetch_source(source, args.max_pages, args.delay)
        except FetchError as e:
            # Failure keeps the last good data untouched; record and move on.
            entry.update({"last_error_at": now_iso(), "last_error": str(e)[:300]})
            status["sources"][name] = entry
            print(f"[{name}] FAILED: {e} (existing data kept)", file=sys.stderr)
            continue
        any_success = True
        seen_at = now_iso()
        # Merge per category meta, preserving independence of items.
        by_meta = {}
        for it in items:
            meta = it.pop("_meta", {})
            by_meta.setdefault(json.dumps(meta, sort_keys=True), (meta, []))[1].append(it)
        totals = {"new": 0, "updated": 0, "cancelled": 0, "review": 0}
        for meta, group in by_meta.values():
            jobs, review, stats = merge_jobs(jobs, group, meta, seen_at)
            all_review.extend(review)
            for k in totals:
                totals[k] += stats[k]
        entry.update({
            "last_success_at": seen_at, "last_error": None,
            "robots": info["robots"], "pages_fetched": info["pages_fetched"],
            "items_found": info["items_found"],
            "partial_errors": info["errors"], **totals,
        })
        status["sources"][name] = entry
        print(f"[{name}] ok: {info['items_found']} items, {totals}")

    status["total_jobs"] = len(jobs)
    status["active_jobs"] = sum(1 for j in jobs if j.get("status") == "active")

    if args.dry_run:
        print(json.dumps({"dry_run": True, "total_jobs": len(jobs),
                          "review_items": len(all_review), "status": status},
                         ensure_ascii=False, indent=2))
        return 0

    # updated_at only advances when a fetch actually succeeded; otherwise the
    # file keeps honestly showing the age of the last good data.
    updated_at = now_iso() if any_success else existing.get("updated_at")
    atomic_write_json(JOBS_PATH, {"updated_at": updated_at, "jobs": jobs})
    atomic_write_json(STATUS_PATH, status)

    if all_review:
        review_doc = load_json(REVIEW_PATH, {"updated_at": None, "items": []})
        known = {json.dumps(i.get("raw"), sort_keys=True) for i in review_doc["items"]}
        for item in all_review:
            if json.dumps(item["raw"], sort_keys=True) not in known:
                review_doc["items"].append(item)
        review_doc["items"] = review_doc["items"][-500:]
        review_doc["updated_at"] = now_iso()
        atomic_write_json(REVIEW_PATH, review_doc)

    # Regenerate detail pages + sitemap/robots, and social drafts (preview).
    sys.path.insert(0, str(ROOT / "scripts"))
    import generate_pages
    import social_preview
    generate_pages.generate(JOBS_PATH, ROOT / "public")
    social_preview.write_drafts(JOBS_PATH, ROOT / "data" / "social-drafts.md")
    print(f"done: {len(jobs)} jobs ({status['active_jobs']} active), "
          f"{len(all_review)} to review")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="fetch and merge in memory; write nothing")
    ap.add_argument("--source", help="only run this source (by name)")
    ap.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                    help="max listing pages per category (default 5)")
    ap.add_argument("--delay", type=float, default=DEFAULT_DELAY_S,
                    help="min seconds between requests (default 2)")
    ap.add_argument("--offline-fixture",
                    help="parse a local HTML file, print JSON to stdout, write nothing")
    args = ap.parse_args(argv)
    if args.delay < 0:
        ap.error("--delay must be >= 0")
    if args.offline_fixture:
        html_text = Path(args.offline_fixture).read_text(encoding="utf-8")
        items = parse_listing(html_text, "https://www.emploi-public.ma")
        print(json.dumps(items, ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
