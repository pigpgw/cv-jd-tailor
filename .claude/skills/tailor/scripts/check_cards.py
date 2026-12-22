#!/usr/bin/env python3
"""Check an application folder's TOML `card` references and PDFs against the Notion snapshot.

  python3 .claude/skills/tailor/scripts/check_cards.py workflow/지원전/회사_공고ID

- ERROR  a `card` value is not the exact title of a card in .cache/notion (typo, merged or deleted card)
- WARN   a cited card is `확인 필요`: its numbers must not appear, only its stated facts
- ERROR  a PDF contains a `쓰면 안 되는 표현` of any cited card: every quoted phrase, plus unquoted
         phrases with an "N" number slot ("품질 N% 향상"); "N" matches any number. Unquoted descriptions
         ("근거 없는 수치") are left to the evidence-auditor agent.
- WARN   a resume bullet only lists what was built (writing.md "AI 시대에 bullet이 되지 않는 것")
- ERROR  a PDF contains an internal identifier from assets/식별자_차단목록.txt (local, not in Git)
Run notion_snapshot.py first. Exit 1 on any ERROR.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import DOCS  # noqa: E402
from doc_schema import ROOT  # noqa: E402
from validate_package import read_pdf  # noqa: E402

SNAPSHOT = Path(os.environ.get("NOTION_SNAPSHOT", ROOT / ".cache/notion"))
BLOCKLIST = Path(os.environ.get("IDENTIFIER_BLOCKLIST", ROOT / "assets/식별자_차단목록.txt"))
QUOTED = re.compile(r'["“]([^"”]{2,80})["”]')
NUMBER_SLOT = re.compile(r"(?<![A-Za-z])[Nn](?![A-Za-z])")
# A bullet that only lists what was built: ends in 구현/개발/적용 and names no problem, reason or check.
FEATURE_ONLY_END = re.compile(r"(구현|개발|구성|적용|작업|제작)(했|하였)습니다\.?$")
SUBSTANCE = re.compile(r"문제|원인|때문|위해|대신|막|방지|줄|해결|검증|확인|측정|→|오류|실패|제약|않도록|없도록|\d")


def feature_only(node, path: str, found: list[str]) -> list[str]:
    """Resume bullets/evidence text that read as a feature list (writing.md: AI 시대에 bullet이 되지 않는 것)."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in {"bullets", "text"}:
                for line in [value] if isinstance(value, str) else value if isinstance(value, list) else []:
                    if isinstance(line, str) and FEATURE_ONLY_END.search(line.strip()) and not SUBSTANCE.search(line):
                        found.append(f"{path}{key}: {line.strip()[:70]}")
            else:
                feature_only(value, f"{path}{key}.", found)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            feature_only(item, f"{path[:-1]}[{i}].", found)
    return found


def squash(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣\x00]", "", value)


def card_refs(node, found: list[str]) -> list[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "card":
                for title in [value] if isinstance(value, str) else value if isinstance(value, list) else []:
                    if isinstance(title, str) and title.strip():
                        found.append(title.strip())
            else:
                card_refs(value, found)
    elif isinstance(node, list):
        for item in node:
            card_refs(item, found)
    return found


def forbidden_patterns(card_text: str) -> list[tuple[str, re.Pattern]]:
    patterns = []
    # Phrases may follow on the same line or as an indented list under it; join both into one line.
    card_text = re.sub(r"(쓰면 안 되는 표현[^\n]*)((?:\n[ \t]+[^\n]*)+)",
                       lambda m: m[1] + re.sub(r"\s*\n[ \t]+(?:- )?", ", ", m[2]), card_text)
    for line in card_text.splitlines():
        if "쓰면 안 되는 표현" not in line:
            continue
        rest = re.sub(r"\([^)]*\)", "", QUOTED.sub(",", line.split("쓰면 안 되는 표현", 1)[1]))
        templates = [seg.strip(" :,.") for seg in rest.split(",") if NUMBER_SLOT.search(seg)]
        for phrase in QUOTED.findall(line) + [t for t in templates if t]:
            core = squash(NUMBER_SLOT.sub("\x00", phrase))
            if len(core.replace("\x00", "")) < 3:
                continue
            regex = re.escape(core).replace("\x00", r"\d+").replace(re.escape("\x00"), r"\d+")
            patterns.append((phrase, re.compile(regex)))
    return patterns


def identifier_patterns() -> list[re.Pattern]:
    if not BLOCKLIST.is_file():
        return []
    lines = BLOCKLIST.read_text(encoding="utf-8").splitlines()
    return [re.compile(line.strip()) for line in lines if line.strip() and not line.startswith("#")]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    folder = Path(sys.argv[1])
    index_file = SNAPSHOT / "index.json"
    if not index_file.is_file():
        print("ERROR no Notion snapshot — run notion_snapshot.py first")
        return 2
    cards = {c["title"]: c for c in json.loads(index_file.read_text(encoding="utf-8"))["cards"]}

    errors, warnings, cited = [], [], []
    texts: dict[str, str] = {}
    for stem, *_rest in DOCS.values():
        data_file = folder / f"{stem}.toml"
        if not data_file.is_file():
            continue
        data = tomllib.loads(data_file.read_text(encoding="utf-8"))
        refs = card_refs(data, [])
        if stem.endswith("이력서"):
            warnings += [f"{data_file.name}: feature-list bullet (no problem/decision/check): {w}"
                         for w in feature_only(data, "", [])]
        for ref in refs:
            card = cards.get(ref)
            if card is None:
                errors.append(f"{data_file.name}: card not in snapshot: {ref}")
            elif ref not in cited:
                cited.append(ref)
                if card["검증 상태"] != "확인됨":
                    warnings.append(f"{data_file.name}: cites 확인 필요 card (no numbers from it): {ref}")
        pdf = folder / f"{stem}.pdf"
        if pdf.is_file():
            texts[pdf.name] = read_pdf(pdf)

    for ref in cited:
        body = (SNAPSHOT / "cards" / f"{cards[ref]['id']}.md").read_text(encoding="utf-8")
        for phrase, pattern in forbidden_patterns(body.split("<details>")[0]):
            for name, text in texts.items():
                if pattern.search(squash(text)):
                    errors.append(f"{name}: forbidden expression of card '{ref[:40]}': {phrase}")
    for pattern in identifier_patterns():
        for name, text in texts.items():
            match = pattern.search(text)
            if match:
                errors.append(f"{name}: internal identifier (일반화 필요): {match.group(0)}")

    print(f"Cards cited: {len(cited)} | PDFs: {len(texts)} | Errors: {len(errors)} | Warnings: {len(warnings)}")
    for line in errors:
        print(f"ERROR {line}")
    for line in warnings:
        print(f"WARN {line}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
