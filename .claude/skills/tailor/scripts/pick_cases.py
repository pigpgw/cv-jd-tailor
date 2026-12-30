#!/usr/bin/env python3
"""Write an application's 박건우_포트폴리오.toml from the cases in Notion cards, copying them verbatim.

  python3 .claude/skills/tailor/scripts/pick_cases.py workflow/지원전/회사_공고ID \
      --role "백엔드 개발" --headline "..." --case "명세 기반" --case "SQS·Worker"

A case is the ```toml block under "## 포트폴리오 사례" in a 성과 card, read from the .cache/notion snapshot
(run notion_snapshot.py first). Fix case text in Notion, then refresh the snapshot.
Pictures come from the Notion cards only: every PNG/JPG on the cited cards is a candidate, listed on output with
* on the used ones. Without --image, the ones under the heading are used; --image CASE CAPTION
picks the one that fits the posting better. GIFs are never candidates: a PDF shows no motion.
--case matches a substring of a case title or card title, in the order given.
The 'AI 활용' case (명세 기반 AI 개발) is always included; it is added first if not picked
(--no-required leaves it out, only when the user asks).
Cases are copied unchanged so wording stays identical across applications; only role, headline and
summary are per-application; [[projects]] blocks already in the file are kept. Run build.py afterwards.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_schema import ROOT  # noqa: E402

CARDS = ROOT / ".cache/notion/cards"
CASE_BLOCK = re.compile(r"^## 포트폴리오 사례\s*\n(.*?)^```toml\n(.*?)^```(.*?)(?=^## |\Z)", re.M | re.S)
IMAGE = re.compile(r"^!\[(.*)\]\((/\S+)\)\s*$", re.M)
PDF_IMAGES = {".png", ".jpg", ".jpeg", ".svg", ".webp"}
REQUIRED = "명세 기반 AI 개발"
MAX_CASES = 8  # with [[projects]] cases flow under their project (build.py page limit)


def pictures(text: str) -> list[dict]:
    found = [{"path": src, "caption": re.sub(r"\\(.)", r"\1", caption)} for caption, src in IMAGE.findall(text)]
    return [{k: v for k, v in image.items() if v} for image in found if Path(image["path"]).suffix in PDF_IMAGES]


def candidates(case: dict, folder: Path) -> list[dict]:
    """Pictures the case may show: the ones it uses now, then the rest on its cited cards."""
    cited = [case["card"]] if isinstance(case["card"], str) else case["card"]
    texts = {re.search(r"^title: (.*)$", t, re.M).group(1): t
             for t in (p.read_text(encoding="utf-8") for p in folder.glob("*.md"))}
    found = list(case.get("images", []))
    for image in [i for title in cited for i in pictures(texts.get(title, ""))]:
        if image.get("caption") not in [i.get("caption") for i in found]:
            found.append(image)
    return found


def load_library(folder: Path) -> list[dict]:
    """One case per card. The card holding the block is cited first; `card` in the block adds other cards."""
    cases = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = re.search(r"^title: (.*)$", text, re.M).group(1)
        block = CASE_BLOCK.search(text)
        if not block:
            if "## 포트폴리오 사례" in text:
                raise ValueError(f"{title}: no toml code block under '포트폴리오 사례'")
            continue
        try:
            case = tomllib.loads(block.group(2))
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f"{title}: 포트폴리오 사례 TOML error: {exc}") from exc
        if "title" not in case:
            raise ValueError(f"{title}: 포트폴리오 사례 has no title")
        if "images" in case:
            raise ValueError(f"{title}: 그림은 [[images]] 대신 Notion 카드의 「포트폴리오 사례」 제목 밑에 넣는다")
        images = pictures(block.group(1) + block.group(3))
        if images:
            case["images"] = images
        extra = case.pop("card", [])
        cases.append({"card": [title, *extra] if extra else title, **case})
    return cases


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
    parser.add_argument("--role", default="")
    parser.add_argument("--headline", default="")
    parser.add_argument("--summary", action="append", default=[])
    parser.add_argument("--case", action="append", default=[], help="title/card substring, in order")
    parser.add_argument("--image", nargs=2, action="append", default=[], metavar=("CASE", "CAPTION"),
                        help="show this picture in the case (substrings); repeat for a second picture")
    parser.add_argument("--cards", type=Path, default=CARDS)
    parser.add_argument("--no-required", action="store_true",
                        help="leave out the AI 활용 case (only when the user asks)")
    args = parser.parse_args()

    try:
        library = load_library(args.cards)
    except ValueError as exc:
        print(f"ERROR {exc}")
        return 2
    if not library:
        print("ERROR no cases in the Notion snapshot — run notion_snapshot.py first")
        return 2
    picks = args.case if args.no_required or any(REQUIRED in p for p in args.case) else [REQUIRED, *args.case]
    chosen = []
    for pick in picks:
        hits = [c for c in library if pick in c["title"] or any(pick in t for t in ([c["card"]] if isinstance(c["card"], str) else c["card"]))]
        if len(hits) != 1:
            names = "\n  ".join(c["title"] for c in library)
            print(f"ERROR --case {pick!r} matched {len(hits)} cases. Library:\n  {names}")
            return 2
        if hits[0] not in chosen:
            chosen.append(hits[0])
    if len(chosen) > MAX_CASES:
        print(f"ERROR {len(chosen)} cases; a portfolio has at most {MAX_CASES}")
        return 2

    options = {case["title"]: candidates(case, args.cards) for case in chosen}
    selected: dict[str, list[dict]] = {}
    for case_part, caption in args.image:
        hits = [(c, i) for c in chosen if case_part in c["title"] for i in options[c["title"]] if caption in i.get("caption", "")]
        if len(hits) != 1:
            print(f"ERROR --image {case_part!r} {caption!r} matched {len(hits)} pictures")
            for case in chosen:
                print(f"  {case['title']}: " + " / ".join(i.get("caption", i["path"]) for i in options[case["title"]]))
            return 2
        selected.setdefault(hits[0][0]["title"], []).append(hits[0][1])
    for case in chosen:
        if case["title"] in selected:
            case["images"] = selected[case["title"]]

    # role and headline are optional: leave them out of the file when empty
    head = [f"{k} = {q(v)}" for k, v in (("role", args.role), ("headline", args.headline)) if v]
    if args.summary:
        head.append(f"summary = {emit_value(args.summary)}")
    body = "\n".join(emit_case(c) for c in chosen)
    out = args.folder / "박건우_포트폴리오.toml"
    # [[projects]] are written per application from Notion facts; keep them when re-picking cases
    old = out.read_text(encoding="utf-8") if out.exists() else ""
    if "[[projects]]" in old:
        body = old[old.index("[[projects]]"):old.index("[[cases]]") if "[[cases]]" in old else None] + body
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# Notion 성과 카드의 「포트폴리오 사례」에서 복사. 사례 본문은 Notion에서 고친다.\n\n"
                   + "\n".join(head) + "\n\n" + body, encoding="utf-8")
    print(f"OK {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: " + " / ".join(c["title"] for c in chosen))
    for case in chosen:
        for image in options[case["title"]]:
            mark = "*" if image in case.get("images", []) else " "
            print(f"  {mark} [{case['title'][:24]}] {image.get('caption', image['path'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
