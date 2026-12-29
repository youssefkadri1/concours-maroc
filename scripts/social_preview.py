#!/usr/bin/env python3
"""Write social-media post DRAFTS to data/social-drafts.md. Preview only:
this script never posts anything and makes no network requests. A human
reviews and publishes manually."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://concours-maroc.kadri-y657.workers.dev"
HEADER = """# مسودات منشورات — معاينة فقط، لا نشر تلقائي

> هذه مسودات مولّدة من `public/jobs.json` للمراجعة اليدوية فقط.
> لا تُنشر تلقائياً في أي منصة. راجع كل مسودة وتحقق من المصدر الرسمي قبل النشر.

"""


def write_drafts(jobs_path, out_path):
    jobs_path, out_path = Path(jobs_path), Path(out_path)
    try:
        doc = json.loads(jobs_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {"jobs": []}
    active = [j for j in doc.get("jobs", []) if j.get("status") == "active"]
    active.sort(key=lambda j: j.get("deadline") or "9999")

    parts = [HEADER]
    if not active:
        parts.append("_لا توجد مباريات نشطة حالياً — لا مسودات._\n")
    for job in active:
        lines = [f"## {job.get('title') or job.get('slug')}", ""]
        if job.get("organization"):
            lines.append(f"🏛️ {job['organization']}")
        if job.get("positions"):
            lines.append(f"📌 عدد المناصب: {job['positions']}")
        if job.get("deadline"):
            lines.append(f"⏳ آخر أجل للترشيح: {job['deadline'].replace('T', ' — ')[:18]}")
        if job.get("exam_date"):
            lines.append(f"📝 تاريخ المباراة: {job['exam_date'][:10]}")
        lines.append(f"🔗 التفاصيل: {BASE_URL}/concours/{job['slug']}/")
        official = job.get("official_url") or job.get("source_url")
        if official:
            lines.append(f"📄 المصدر الرسمي: {official}")
        lines.append("")
        lines.append("#مباريات_التوظيف #المغرب #ConcoursMaroc")
        lines.append("\n---\n")
        parts.append("\n".join(lines))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(parts), encoding="utf-8")
    return len(active)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", default=str(ROOT / "public" / "jobs.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "social-drafts.md"))
    args = ap.parse_args(argv)
    n = write_drafts(args.jobs, args.out)
    print(f"wrote {n} draft(s) to {args.out} (preview only, nothing posted)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
