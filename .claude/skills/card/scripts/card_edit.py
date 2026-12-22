#!/usr/bin/env python3
"""Write to the Notion achievement DB (성과 DB). Every write is shown to the user first.

  python3 .claude/skills/card/scripts/card_edit.py find <title substring>
  python3 .claude/skills/card/scripts/card_edit.py apply <spec.json>
  python3 .claude/skills/card/scripts/card_edit.py create <spec.json>
  python3 .claude/skills/card/scripts/card_edit.py archive <page id> [<page id> ...]

apply spec:  {"id": "<page id>", "edits": [{"old": "<exact text>", "new": "<text>"}],
              "props": {"검증 상태": "확인됨", "제목": "...", "근거 링크": "...", "기술": ["React"]},
              "archive": false}
create spec: {"props": {"제목": "...", "경험": "...", "유형": "...", "기여": "...", "검증 상태": "...",
              "공개 범위": "...", "기술": [...], "근거 링크": "..."}, "body": "## 상황\\n..."}
An apply spec may also be a JSON list of such objects; all are applied, then one refresh.
`old` must match the card's current Markdown exactly (read it from .cache/notion/cards/<id>.md; toggles are in raw/<id>.md).
Refreshes the snapshot once afterwards so later checks see the change.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT = ROOT / ".cache/notion"
CARD_DB = "43c7caa087bd814f8aaaeca2f1934c99"
SELECTS = {"경험", "유형", "기여", "검증 상태", "공개 범위"}


def composio(slug: str, args: dict) -> dict:
    proc = subprocess.run(["composio", "execute", slug, "-d", json.dumps(args, ensure_ascii=False)],
                          capture_output=True, text=True)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"{slug}: unreadable output: {(proc.stderr or proc.stdout)[:400]}")
    if result.get("storedInFile"):
        result = json.loads(Path(result["outputFilePath"]).read_text(encoding="utf-8"))
    if not result.get("successful"):
        raise SystemExit(f"{slug} failed: {str(result.get('error'))[:400]}")
    return result.get("data", {})


def page_props(props: dict) -> dict:
    out = {}
    for key, value in props.items():
        if key == "제목":
            out[key] = {"title": [{"text": {"content": value}}]}
        elif key in SELECTS:
            out[key] = {"select": {"name": value}}
        elif key == "기술":
            out[key] = {"multi_select": [{"name": v.replace(",", " ")} for v in value]}
        else:
            out[key] = {"rich_text": [{"text": {"content": value[:1900]}}]}
    return out


def refresh() -> None:
    subprocess.run([sys.executable, str(ROOT / ".claude/skills/tailor/scripts/notion_snapshot.py")], check=False)


def apply_one(spec: dict) -> None:
    if spec.get("edits"):
        composio("NOTION_UPDATE_PAGE_MARKDOWN", {"page_id": spec["id"], "type": "update_content",
                 "update_content": {"content_updates": [{"old_str": e["old"], "new_str": e["new"]}
                                                        for e in spec["edits"]]}})
    if spec.get("props"):
        composio("NOTION_UPDATE_PAGE", {"page_id": spec["id"], "properties": page_props(spec["props"])})
    if spec.get("archive"):
        composio("NOTION_UPDATE_PAGE", {"page_id": spec["id"], "archived": True})


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in {"find", "apply", "create", "archive"}:
        print(__doc__)
        return 2
    command, arg = sys.argv[1], " ".join(sys.argv[2:])
    if command == "find":
        index = json.loads((SNAPSHOT / "index.json").read_text(encoding="utf-8"))["cards"]
        for card in index:
            if arg in card["title"]:
                print(f"{card['id']}  [{card['경험']} · {card['검증 상태']}]  {card['title']}")
                print(f"    {SNAPSHOT / 'cards' / (card['id'] + '.md')}")
        return 0

    if command == "archive":
        for page_id in sys.argv[2:]:
            composio("NOTION_UPDATE_PAGE", {"page_id": page_id, "archived": True})
            print(f"archived {page_id}")
        refresh()
        return 0

    spec = json.loads(Path(arg).read_text(encoding="utf-8"))
    if command == "create":
        props = [{"name": k, "type": "title" if k == "제목" else "select" if k in SELECTS
                  else "multi_select" if k == "기술" else "rich_text",
                  "value": ", ".join(v) if isinstance(v, list) else v} for k, v in spec["props"].items()]
        data = composio("NOTION_INSERT_ROW_DATABASE", {"database_id": CARD_DB, "properties": props})
        page_id = (data.get("response_data") or data).get("id") or data.get("id")
        composio("NOTION_UPDATE_PAGE_MARKDOWN", {"page_id": page_id, "type": "replace_content",
                                                 "replace_content": {"new_str": spec["body"]}})
        print(f"created {page_id}")
    else:
        for one in spec if isinstance(spec, list) else [spec]:
            apply_one(one)
            print(f"updated {one['id']}")
    refresh()
    return 0


if __name__ == "__main__":
    sys.exit(main())
