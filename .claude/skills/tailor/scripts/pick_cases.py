#!/usr/bin/env python3
"""Write an application's 박건우_포트폴리오.toml from the case library, copying cases verbatim.

  python3 .claude/skills/tailor/scripts/pick_cases.py workflow/지원전/회사_공고ID \
      --role "백엔드 개발" --headline "..." --case "명세 기반" --case "SQS·Worker"

--case matches a substring of a case title or card in assets/portfolio/사례모음.toml, in the order given.
The 'AI 활용' case (명세 기반 AI 개발) is always included; it is added first if not picked.
Cases are copied unchanged so wording stays identical across applications; only role, headline and
summary are per-application. Run build.py afterwards (portfolio limit: 3 pages).
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_schema import ROOT  # noqa: E402

LIBRARY = ROOT / "assets/portfolio/사례모음.toml"
REQUIRED = "명세 기반 AI 개발"
MAX_CASES = 3


def q(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def emit_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[\n" + "".join(f"  {q(v)},\n" for v in value) + "]"
    if "\n" in value:
        return "'''\n" + value.lstrip("\n") + "'''"
    return q(value)


def emit_case(case: dict) -> str:
    lines = ["[[cases]]"]
    tables = []
    for key, value in case.items():
        if isinstance(value, dict):
            tables.append((f"[cases.{key}]", [value]))
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            tables.append((f"[[cases.{key}]]", value))
        else:
            lines.append(f"{key} = {emit_value(value)}")
    for header, items in tables:
        for item in items:
            lines += ["", f"  {header}"] + [f"  {k} = {emit_value(v)}" for k, v in item.items()]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--role", required=True)
    parser.add_argument("--headline", required=True)
    parser.add_argument("--summary", action="append", default=[])
    parser.add_argument("--case", action="append", default=[], help="title/card substring, in order")
    parser.add_argument("--library", type=Path, default=LIBRARY)
    args = parser.parse_args()

    library = tomllib.loads(args.library.read_text(encoding="utf-8"))["cases"]
    picks = args.case if any(REQUIRED in p for p in args.case) else [REQUIRED, *args.case]
    chosen = []
    for pick in picks:
        hits = [c for c in library if pick in c["title"] or pick in c.get("card", "")]
        if len(hits) != 1:
            names = "\n  ".join(c["title"] for c in library)
            print(f"ERROR --case {pick!r} matched {len(hits)} cases. Library:\n  {names}")
            return 2
        if hits[0] not in chosen:
            chosen.append(hits[0])
    if len(chosen) > MAX_CASES:
        print(f"ERROR {len(chosen)} cases; a portfolio has at most {MAX_CASES} (3 pages)")
        return 2

    head = [f"role = {q(args.role)}", f"headline = {q(args.headline)}"]
    if args.summary:
        head.append(f"summary = {emit_value(args.summary)}")
    body = "\n".join(emit_case(c) for c in chosen)
    out = args.folder / "박건우_포트폴리오.toml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# assets/portfolio/사례모음.toml에서 복사. 사례 본문은 사례모음에서 고친다.\n\n"
                   + "\n".join(head) + "\n\n" + body, encoding="utf-8")
    print(f"OK {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: " + " / ".join(c["title"] for c in chosen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
