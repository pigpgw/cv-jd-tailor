#!/usr/bin/env python3
"""Look for a posting in the application history before starting work on it.

  python3 .claude/skills/tailor/scripts/check_duplicate.py <공고 URL 또는 ID> [--company 회사명]

Searches workflow/지원후/00_지원이력.md, workflow/00_제외공고_재지원금지.md and the folder names under
workflow/지원전 and workflow/지원후 for the posting ID(s) and, if given, the company name.
Exit 1 when an ID matches (stop and report), 0 when nothing matches. Company-only matches are
printed for review but do not fail, because one company can post several jobs.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_schema import ROOT  # noqa: E402

WORKFLOW = ROOT / "workflow"
RECORDS = [WORKFLOW / "지원후/00_지원이력.md", WORKFLOW / "00_제외공고_재지원금지.md"]
TRACKING = re.compile(r"^(utm_|ref|source|from|gclid|fbclid|trk|t$)", re.I)


def posting_ids(value: str) -> set[str]:
    """IDs from a URL's path segments and non-tracking query values, or the value itself."""
    if not re.match(r"https?://", value):
        return {value.strip()}
    parts = urlsplit(value)
    ids = {seg for seg in parts.path.split("/") if re.fullmatch(r"[A-Za-z0-9_-]*\d[A-Za-z0-9_-]{3,}", seg)}
    for key, values in parse_qs(parts.query).items():
        if not TRACKING.match(key):
            ids |= {v for v in values if re.fullmatch(r"[A-Za-z0-9_-]*\d[A-Za-z0-9_-]{3,}", v)}
    return ids


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("posting", help="posting URL or ID")
    parser.add_argument("--company")
    args = parser.parse_args()

    ids = posting_ids(args.posting)
    print("Posting IDs: " + (", ".join(sorted(ids)) or "(none found — pass the ID directly)"))
    hits, company_hits = [], []
    for record in RECORDS:
        if not record.is_file():
            continue
        for number, line in enumerate(record.read_text(encoding="utf-8").splitlines(), 1):
            if any(re.search(rf"(?<![A-Za-z0-9]){re.escape(i)}(?![A-Za-z0-9])", line) for i in ids):
                hits.append(f"{record.relative_to(ROOT)}:{number}: {line.strip()[:160]}")
            elif args.company and args.company in line:
                company_hits.append(f"{record.relative_to(ROOT)}:{number}: {line.strip()[:160]}")
    for stage in ("지원전", "지원후"):
        for folder in sorted((WORKFLOW / stage).glob("*")):
            if folder.is_dir() and any(folder.name.endswith("_" + i) for i in ids):
                hits.append(f"workflow/{stage}/{folder.name}/ (folder)")
            elif folder.is_dir() and args.company and folder.name.startswith(args.company):
                company_hits.append(f"workflow/{stage}/{folder.name}/ (folder, same company)")

    for line in hits:
        print(f"DUPLICATE {line}")
    for line in company_hits:
        print(f"REVIEW same company: {line}")
    if hits:
        print("STOP: this posting already appears in the history. Report it instead of starting work.")
        return 1
    print("No ID match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
