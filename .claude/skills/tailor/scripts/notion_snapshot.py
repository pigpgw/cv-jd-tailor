#!/usr/bin/env python3
"""Write a read-only copy of the Notion fact source to .cache/notion/ via the Composio CLI.

Output:
  .cache/notion/main.md        main page (basic info, timeline, certificates)
  .cache/notion/summary.md     a few lines per card, to pick cards without opening them all
  .cache/notion/cards/<id>.md  one file per 성과 DB card, properties as front matter, toggles left out
  .cache/notion/raw/<id>.md    the card's toggles (원문·원본 자료), read only when the card itself is not enough
  .cache/notion/index.json     card list with properties and last_edited_time
  .cache/notion-images/        pictures uploaded to cards; card links point here (Notion's own links expire)

Never edit these files by hand: fix facts in Notion and run this again.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MAIN_PAGE = "3c77caa087bd80ff9d73f63aeeebb4d7"
CARD_DB = "43c7caa087bd814f8aaaeca2f1934c99"
# Project-level achievement DBs under the main page, with their own schema. Rows are mapped onto
# 성과 DB properties: 상태 "검증 완료" -> 검증 상태 "확인됨"; other text properties go into the body.
PROJECT_DBS = {"43a7caa087bd814a8d5ce805d3d2ccca": "SKALA Digital Audit"}
PROJECT_MAP = {"내 기여": "기여", "기술 키워드": "기술", "근거 링크": "근거 링크", "유형": "유형"}
PROPERTIES = ("경험", "유형", "기여", "검증 상태", "공개 범위", "기술", "근거 링크")
# The only allowed values, defined in CLAUDE.md. A card outside them is reported, not rewritten.
ALLOWED = {
    "유형": {"트러블슈팅", "성능 최적화", "설계 판단", "기술 검토", "기능 구현", "성과"},
    "기여": {"개인", "팀 중 본인 담당", "팀 중 본인 주도", "팀 전체"},
}
# Rate limits, 5xx and timeouts from Composio/Notion are retried; anything else fails at once.
TRANSIENT = re.compile(r"rate|HTTP 5\d\d|unexpected response|timed? ?out|temporar|unavailable", re.I)


def composio(slug: str, args: dict) -> dict:
    last = ""
    for attempt in range(4):
        proc = subprocess.run(
            ["composio", "execute", slug, "-d", json.dumps(args, ensure_ascii=False)],
            capture_output=True, text=True,
        )
        try:
            result = json.loads(proc.stdout)
        except json.JSONDecodeError:
            last = (proc.stderr or proc.stdout)[:300]
            time.sleep(2 * (attempt + 1))
            continue
        if result.get("storedInFile"):
            result = json.loads(Path(result["outputFilePath"]).read_text(encoding="utf-8"))
        if result.get("successful"):
            return result["data"]
        last = str(result.get("error"))[:300]
        if not TRANSIENT.search(last):
            break
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{slug} failed: {last}")


def plain(prop: dict) -> str:
    kind = prop.get("type")
    value = prop.get(kind)
    if kind == "select":
        return (value or {}).get("name", "")
    if kind == "multi_select":
        return ", ".join(item["name"] for item in value or [])
    if kind in ("title", "rich_text"):
        return "".join(item.get("plain_text", "") for item in value or [])
    return ""


def page_markdown(page_id: str) -> str:
    return composio("NOTION_GET_PAGE_MARKDOWN", {"page_id": page_id}).get("markdown", "")


# Uploaded files: .../<workspace id>/<file id>/<name>?<signature valid for an hour>
UPLOADED_IMAGE = re.compile(r"(!\[[^\n]*?\]\()(https://prod-files-secure[^)\s]*/([0-9a-f-]{36})/[^)\s?]*?(\.\w+)\?[^)\s]*)\)")


def save_images(body: str, folder: Path) -> str:
    """Download a card's uploaded pictures once and point the markdown at the local files."""
    def local(match: re.Match) -> str:
        path = folder / f"{match[3]}{match[4].lower()}"
        if not path.is_file():
            folder.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + ".part")
            try:
                with urllib.request.urlopen(match[2], timeout=60) as response:
                    part.write_bytes(response.read())
            except OSError as exc:
                raise RuntimeError(f"image download failed ({path.name}): {exc}") from exc
            part.rename(path)
        return f"{match[1]}/{path.relative_to(ROOT)})" if path.is_relative_to(ROOT) else f"{match[1]}{path})"
    return UPLOADED_IMAGE.sub(local, body)


# From the first toggle to the last closing tag before the sections that may follow toggles (card/SKILL.md order).
# Pasted originals hold headings and stray closing tags of their own, so those cannot end the match.
TOGGLES = re.compile(r"^<details>(?:(?!^## (?:포트폴리오 사례|원문 이미지)).)*^</details>[ \t]*\n?", re.S | re.M)


def split_raw(body: str) -> tuple[str, str]:
    """(card without its toggles, the toggles). Originals are 60% of all text and rarely needed."""
    return TOGGLES.sub("", body), "\n".join(TOGGLES.findall(body))


def summary(card: dict, body: str) -> str:
    """What picking a card needs: tags, the first situation line, and the lines written for documents."""
    situation = re.search(r"^## 상황\s*\n(?:- )?(.+)$", body, re.M)
    lines = [f"## {card['title']}", f"id: {card['id']}" + (" · 포트폴리오 사례 있음" if "## 포트폴리오 사례" in body else ""),
             " · ".join(card[name] for name in PROPERTIES if card.get(name) and name not in ("공개 범위", "근거 링크"))]
    if situation:
        lines.append(f"상황: {situation[1][:160]}")
    return "\n".join(lines + re.findall(r"^- (?:이력서 · |핵심 수치).*$", body, re.M)) + "\n"


def unknown_values(cards: list[dict]) -> list[str]:
    """Cards whose 유형 or 기여 is empty or not in ALLOWED, one line each."""
    return [
        f"{card['title']}: {name}={card.get(name) or '(비어 있음)'}"
        for card in cards
        for name, allowed in ALLOWED.items()
        if card.get(name) not in allowed
    ]


def query_cards(database_id: str = CARD_DB) -> list[dict]:
    rows, cursor = [], None
    while True:
        args = {"database_id": database_id, "page_size": 100}
        if cursor:
            args["start_cursor"] = cursor
        data = composio("NOTION_QUERY_DATABASE", args)
        rows += data.get("results", [])
        cursor = data.get("next_cursor")
        if not data.get("has_more"):
            return rows


def extra_props(props: dict, skip) -> str:
    """Text and URL properties outside the index (이력서 · FE, 핵심 수치 ...) as a section above the body, links kept."""
    texts = []
    for name, prop in props.items():
        if name in skip:
            continue
        if prop.get("type") == "rich_text":
            value = "".join(f"[{t['plain_text']}]({t['href']})" if t.get("href") else t["plain_text"] for t in prop["rich_text"])
        else:
            value = prop.get("url") if prop.get("type") == "url" else ""
        if value:
            texts.append(f"- {name}: {value}")
    return "## 속성\n" + "\n".join(texts) + "\n\n" if texts else ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT / ".cache/notion")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if shutil.which("composio") is None:
        print("ERROR composio CLI not found. Install and log in: https://docs.composio.dev")
        return 2

    try:
        rows = query_cards()
        cards, extras = [], {}
        for row in rows:
            props = row["properties"]
            title = next(plain(p) for p in props.values() if p.get("type") == "title")
            cards.append({
                "id": row["id"].replace("-", ""),
                "title": title,
                "last_edited": row.get("last_edited_time"),
                "url": row.get("url"),
                **{name: plain(props[name]) for name in PROPERTIES if name in props},
            })
            extras[cards[-1]["id"]] = extra_props(props, PROPERTIES)
        for db, experience in PROJECT_DBS.items():
            for row in query_cards(db):
                props = row["properties"]
                title = next(plain(p) for p in props.values() if p.get("type") == "title")
                card = {"id": row["id"].replace("-", ""), "title": title, "last_edited": row.get("last_edited_time"),
                        "url": row.get("url"), "경험": experience, "공개 범위": "공개",
                        "검증 상태": "확인됨" if plain(props.get("상태", {})) == "검증 완료" else "확인 필요"}
                for src, dst in PROJECT_MAP.items():
                    if src in props:
                        card[dst] = plain(props[src]) or (props[src].get("url") or "")
                extras[card["id"]] = extra_props(props, PROJECT_MAP)
                cards.append(card)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            images = args.out.with_name(args.out.name + "-images")
            bodies = list(pool.map(lambda card: save_images(page_markdown(card["id"]), images), cards))
        bodies = [extras.get(card["id"], "") + body for card, body in zip(cards, bodies)]
        main_md = page_markdown(MAIN_PAGE)
    except RuntimeError as exc:
        print(f"ERROR {exc}")
        return 1

    tmp = args.out.with_name(args.out.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "cards").mkdir(parents=True)
    (tmp / "raw").mkdir()
    (tmp / "main.md").write_text(main_md, encoding="utf-8")
    summaries = []
    for card, full in zip(cards, bodies):
        body, raw = split_raw(full)
        summaries.append(summary(card, body))
        if raw:
            (tmp / "raw" / f"{card['id']}.md").write_text(raw, encoding="utf-8")
            body += f"\n원문: .cache/notion/raw/{card['id']}.md ({len(raw):,}자)"
        front = "\n".join(f"{key}: {card.get(key, '')}" for key in ("title", "id", "url", "last_edited", *PROPERTIES))
        (tmp / "cards" / f"{card['id']}.md").write_text(f"---\n{front}\n---\n{body}\n", encoding="utf-8")
    (tmp / "summary.md").write_text("\n".join(summaries), encoding="utf-8")
    snapshot = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cards": cards}
    (tmp / "index.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(args.out, ignore_errors=True)
    tmp.rename(args.out)

    unverified = sum(card.get("검증 상태") != "확인됨" for card in cards)
    print(f"Snapshot {snapshot['generated_at']}: {len(cards)} cards ({unverified} 확인 필요) -> {args.out}")
    for line in unknown_values(cards):
        print(f"WARN 정의되지 않은 값 {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
