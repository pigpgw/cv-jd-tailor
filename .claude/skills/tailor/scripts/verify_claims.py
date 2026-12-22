#!/usr/bin/env python3
"""Check that every number in an application document is backed by the Notion snapshot.

Each measured value (e.g. 44회, 1,820KB, 1분 10초, 80%, 120/120) in the PDF or Typst
file must appear in the main page or in a card whose 검증 상태 is 확인됨.

  OK          found in main.md or a 확인됨 card
  UNVERIFIED  found only in 확인 필요 cards -> must not be used
  UNSUPPORTED found nowhere                 -> must not be used

This is a mechanical gate: it proves a number exists in the source, not that it is
attached to the right claim. The evidence-auditor agent checks the meaning.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
UNITS = r"(?:%|ms|초|분|시간|KB|MB|GB|회|건|배|개|명|줄|행|학점|원|x(?!x)|X)"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
METRIC = re.compile(rf"(?<![\d.,]){NUMBER}\s*{UNITS}|(?<![\d.]){NUMBER}\s*/\s*{NUMBER}")
DATE = re.compile(r"^(?:19|20)\d{2}(?:[./-]\d{1,2}){0,2}$")


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("ERROR pypdf is required: python3 -m pip install pypdf")
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8")


def normalize(text: str) -> str:
    """Drop thousands separators and the spaces inside a number+unit or a ratio."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(rf"(?<=\d)\s+(?={UNITS})", "", text)
    return re.sub(r"(?<=\d)\s*/\s*(?=\d)", "/", text)


def tokens(text: str) -> list[str]:
    found = []
    for match in METRIC.finditer(text):
        token = normalize(match.group(0)).rstrip(",")
        if "/" in token and DATE.match(token.split("/")[0]):
            continue
        if token not in found:
            found.append(token)
    return found


def evidence(card_text: str) -> str:
    """The card without text written for documents (resume columns, portfolio case) or link addresses:
    a number there must be backed by the card's own body, not by itself."""
    text = re.sub(r"^## 포트폴리오 사례.*?(?=^## |\Z)", "", card_text, flags=re.M | re.S)
    text = re.sub(r"^- 이력서 · .*$", "", text, flags=re.M)
    return re.sub(r"\]\([^)\s]*\)", "]", text)


def contains(haystack: str, token: str) -> bool:
    return re.search(rf"(?<![\d.]){re.escape(token)}", haystack) is not None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("document", type=Path, help="resume PDF or Typst file")
    parser.add_argument("--snapshot", type=Path, default=ROOT / ".cache/notion")
    parser.add_argument("--ignore", nargs="*", default=[], help="tokens to skip, e.g. 4.5 (GPA scale)")
    args = parser.parse_args()

    index = args.snapshot / "index.json"
    if not index.is_file():
        print(f"ERROR no Notion snapshot at {args.snapshot}. Run notion_snapshot.py first.")
        return 2
    cards = json.loads(index.read_text(encoding="utf-8"))["cards"]
    verified, unverified = [], {}
    for card in cards:
        paths = [args.snapshot / folder / f"{card['id']}.md" for folder in ("cards", "raw")]
        body = normalize(evidence("\n".join(p.read_text(encoding="utf-8") for p in paths if p.is_file() or p == paths[0])))
        if card.get("검증 상태") == "확인됨":
            verified.append(body)
        else:
            unverified[card["title"]] = body
    verified.append(normalize((args.snapshot / "main.md").read_text(encoding="utf-8")))
    verified_text = "\n".join(verified)

    ignore = {normalize(item) for item in args.ignore}
    problems = []
    checked = 0
    for token in tokens(read_document(args.document)):
        if token in ignore:
            continue
        checked += 1
        if contains(verified_text, token):
            continue
        sources = [title for title, body in unverified.items() if contains(body, token)]
        if sources:
            problems.append(f"UNVERIFIED {token} — only in 확인 필요 card: {sources[0]}")
        else:
            problems.append(f"UNSUPPORTED {token} — not found in the Notion snapshot")

    print(f"Numbers checked: {checked} | problems: {len(problems)}")
    for line in problems:
        print(line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
