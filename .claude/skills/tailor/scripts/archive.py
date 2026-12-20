#!/usr/bin/env python3
"""After the user confirms submission: add the ledger row and move the folder to 지원후.

  python3 .claude/skills/tailor/scripts/archive.py workflow/지원전/회사_공고ID \
      --date 2026-12-21 --role "직무명" --url "<공고 URL>" --platform 사람인

Company and posting ID come from the folder name ({회사명}_{공고ID}). Refuses to overwrite an
existing archive folder or to add a second row for the same ID. Only run it when the user says
the application was submitted; 지원후 folders are never edited afterwards.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_schema import ROOT  # noqa: E402

ARCHIVE = ROOT / "workflow/지원후"
LEDGER = ARCHIVE / "00_지원이력.md"
HEADER = ("| 지원일 | 회사 | 직무 | 공고 ID | 공고 링크 | 플랫폼 | 제출 이력서 | 상태 |\n"
          "| --- | --- | --- | --- | --- | --- | --- | --- |\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--date", default=date.today().isoformat(), help="KST date, YYYY-MM-DD")
    parser.add_argument("--role", required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--status", default="지원완료")
    args = parser.parse_args()

    folder = args.folder.resolve()
    if folder.parent != (ROOT / "workflow/지원전").resolve() or not folder.is_dir():
        print(f"ERROR not an application folder under workflow/지원전: {args.folder}")
        return 2
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        print("ERROR --date must be YYYY-MM-DD")
        return 2
    company, _, posting_id = folder.name.rpartition("_")
    target = ARCHIVE / folder.name
    if target.exists():
        print(f"ERROR archive already exists: {target.relative_to(ROOT)}")
        return 1
    ledger = LEDGER.read_text(encoding="utf-8") if LEDGER.is_file() else "# 지원 이력\n\n" + HEADER
    if re.search(rf"\|\s*{re.escape(posting_id)}\s*\|", ledger):
        print(f"ERROR posting ID {posting_id} is already in {LEDGER.relative_to(ROOT)}")
        return 1

    resume = target / "박건우_이력서.pdf"
    resume_cell = f"`{resume.relative_to(ROOT)}`" if (folder / resume.name).is_file() else "온라인 입력"
    cells = [args.date, company, args.role, posting_id, args.url.split("#")[0], args.platform, resume_cell, args.status]
    row = "| " + " | ".join(c.replace("|", "/") for c in cells) + " |\n"
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    shutil.move(str(folder), str(target))
    LEDGER.write_text(ledger.rstrip("\n") + "\n" + row, encoding="utf-8")
    print(f"OK moved to {target.relative_to(ROOT)} and added ledger row:\n{row.strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
