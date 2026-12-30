"""Schema checks for 박건우_이력서.toml and 박건우_포트폴리오.toml (shared by build.py and validate_package.py)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TYPST_SYNTAX = re.compile(r"[#\\]")  # strings render as plain text; # or \ means someone wrote Typst markup
BAD_TEXT = re.compile(r"[\u3040-\u30ff\ufffd\u0000]")

STR, OPT_STR, STR_LIST, OPT_STR_LIST = "str", "str?", "str[]", "str[]?"
# `card`: Notion card title(s) behind the item — one title or a list. Not rendered; check_cards.py
# verifies every title exists. Required where the text states experience facts.
CARD, OPT_CARD = "card", "card?"

ENTRY = {"period": STR, "kind": OPT_STR, "title": STR, "stack": OPT_STR, "summary": OPT_STR,
         "bullets": OPT_STR_LIST, "card": OPT_CARD}
GROUP = {"name": STR, "period": OPT_STR, "stack": OPT_STR, "summary": OPT_STR, "bullets": STR_LIST, "card": CARD}
EVIDENCE = {"label": STR, "text": STR, "card": CARD, "link": "url?"}
RESUME = {
    "role": STR, "headline": STR, "motivation": OPT_STR_LIST, "photo": "image?",
    "evidence": ("table[]", EVIDENCE, False),
    "career": ("table[]", {**ENTRY, "groups": ("table[]", GROUP, False)}, False),
    "projects": ("table[]", {**ENTRY, "bullets": STR_LIST, "card": CARD}, False),
    "activities": ("table[]", ENTRY, False),
    "education": ("table[]", ENTRY, True),
    "military": STR_LIST, "language": STR_LIST, "certifications": STR_LIST, "awards": STR_LIST,
}
CASE = {
    "card": CARD, "label": STR, "title": STR, "period": STR, "role": STR, "stack": OPT_STR, "context": OPT_STR,
    "problem": STR_LIST, "decision": OPT_STR_LIST, "implementation": STR_LIST, "result": STR_LIST,
    "limits": OPT_STR_LIST,
    "metrics": ("table[]", {"name": STR, "before": STR, "after": STR, "condition": STR}, False),
    "code": ("table", {"source": "code", "lang": OPT_STR, "caption": OPT_STR, "reconstructed": "bool?"}, False),
    "images": ("table[]", {"path": "image", "caption": OPT_STR}, False),
    "links": ("table[]", {"label": STR, "url": "url"}, False),
}
# A project groups cases like the original portfolio: intro, 주요 기여 및 역할, then its cases.
# `cases` lists substrings of the case titles shown under it.
PROJECT = {"card": CARD, "name": STR, "label": STR, "period": STR, "stack": OPT_STR, "intro": STR_LIST,
           "contributions": OPT_STR_LIST, "cases": OPT_STR_LIST, "links": ("table[]", {"label": STR, "url": "url"}, False)}
PORTFOLIO = {"role": OPT_STR, "headline": OPT_STR, "summary": OPT_STR_LIST,
             "projects": ("table[]", PROJECT, False), "cases": ("table[]", CASE, True)}


def _text(value: str, where: str, errors: list[str]) -> None:
    if not value.strip():
        errors.append(f"{where}: empty text")
    if TYPST_SYNTAX.search(value):
        errors.append(f"{where}: Typst markup {TYPST_SYNTAX.search(value).group(0)!r} — write plain text (no #func, no \\~ escapes)")
    if value.count("*") % 2:
        errors.append(f"{where}: unpaired * (bold markers must come in pairs)")
    if BAD_TEXT.search(value):
        errors.append(f"{where}: kana, replacement or NUL character")


def _check(data: dict, spec: dict, where: str, errors: list[str]) -> None:
    for key in data:
        if key not in spec:
            errors.append(f"{where}.{key}: unknown key (a top-level value written after a [[table]] lands inside it)")
    for key, rule in spec.items():
        path = f"{where}.{key}" if where else key
        value = data.get(key)
        if rule is None:  # free-form trace field, not rendered
            continue
        if isinstance(rule, tuple):
            kind, sub, required = rule
            if value is None:
                if required:
                    errors.append(f"{path}: required")
                continue
            items = [value] if kind == "table" else value
            if kind == "table" and not isinstance(value, dict) or kind == "table[]" and not (
                isinstance(value, list) and all(isinstance(item, dict) for item in value)
            ):
                errors.append(f"{path}: must be {'a [table]' if kind == 'table' else 'an array of [[tables]]'}")
                continue
            if required and not items:
                errors.append(f"{path}: needs at least one entry")
            for i, item in enumerate(items):
                _check(item, sub, path if kind == "table" else f"{path}[{i}]", errors)
            continue
        optional = rule.endswith("?")
        base = rule.rstrip("?")
        if value is None:
            if not optional:
                errors.append(f"{path}: required")
            continue
        if base == STR:
            if not isinstance(value, str):
                errors.append(f"{path}: must be text")
            else:
                _text(value, path, errors)
        elif base == STR_LIST:
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                errors.append(f"{path}: must be an array of text")
            else:
                if not value and not optional:
                    errors.append(f"{path}: needs at least one item")
                for i, v in enumerate(value):
                    _text(v, f"{path}[{i}]", errors)
        elif base == CARD:
            titles = [value] if isinstance(value, str) else value
            if not (isinstance(titles, list) and titles and all(isinstance(t, str) and t.strip() for t in titles)):
                errors.append(f"{path}: must be a card title or a list of card titles")
        elif base == "bool" and not isinstance(value, bool):
            errors.append(f"{path}: must be true or false")
        elif base == "code" and not (isinstance(value, str) and value.strip()):
            errors.append(f"{path}: must be non-empty code text")
        elif base == "url" and not (isinstance(value, str) and re.match(r"https?://\S+$", value)):
            errors.append(f"{path}: must be an http(s) URL")
        elif base == "image":
            if not (isinstance(value, str) and value.startswith("/")):
                errors.append(f"{path}: must be a repo-root path like /assets/...")
            elif not (ROOT / value.lstrip("/")).is_file():
                errors.append(f"{path}: image file not found: {value}")


# First page must open with strengths, not a wall of self-introduction (writing.md "첫 페이지").
# Limits are characters, sized to the template: ~1 rendered line of headline, ~6 lines of motivation in two paragraphs.
HEADLINE_MAX, MOTIVATION_MAX, EVIDENCE_TEXT_MAX = 50, 400, 120
BULLET_LINK = re.compile(r"\s*\[[^\]]+\]\(https?://\S+\)$")  # optional trailing link, drawn beside the title
BULLET_MAX = 130  # one flowing sentence, at most two rendered lines


def _first_page(data: dict, errors: list[str]) -> None:
    plain = lambda v: v.replace("*", "")
    if isinstance(data.get("headline"), str) and len(plain(data["headline"])) > HEADLINE_MAX:
        errors.append(f"headline: {len(plain(data['headline']))} chars > {HEADLINE_MAX} — keep it to one line")
    motivation = data.get("motivation")
    if isinstance(motivation, list):
        total = sum(len(plain(m)) for m in motivation if isinstance(m, str))
        if total > MOTIVATION_MAX:
            errors.append(f"motivation: {total} chars > {MOTIVATION_MAX} — two short paragraphs; the evidence below carries the proof")
    for i, e in enumerate(data.get("evidence") or []):
        if isinstance(e, dict) and isinstance(e.get("text"), str) and len(plain(e["text"])) > EVIDENCE_TEXT_MAX:
            errors.append(f"evidence[{i}].text: {len(plain(e['text']))} chars > {EVIDENCE_TEXT_MAX} — one claim, details go in career bullets")


def _noun_endings(data: dict, errors: list[str]) -> None:
    """Resume bullets and evidence end in a result noun (개조식), not '~습니다.'"""
    items = [(f"evidence[{i}].text", e.get("text")) for i, e in enumerate(data.get("evidence") or [])]
    for i, c in enumerate(data.get("career") or []):
        for j, g in enumerate(c.get("groups") or []):
            items += [(f"career[{i}].groups[{j}].bullets[{k}]", b) for k, b in enumerate(g.get("bullets") or [])]
    for i, p in enumerate(data.get("projects") or []):
        items += [(f"projects[{i}].bullets[{k}]", b) for k, b in enumerate(p.get("bullets") or [])]
    for path, text in items:
        if isinstance(text, str):
            text = BULLET_LINK.sub("", text)
        if isinstance(text, str) and path.count("bullets") and len(text.replace("*", "")) > BULLET_MAX:
            errors.append(f"{path}: {len(text.replace('*', ''))} chars; keep a bullet to {BULLET_MAX}: one sentence, at most two lines")
        if isinstance(text, str) and re.search(r"다[.)\]]*\s*$", text.strip()):
            errors.append(f"{path}: end with a result noun (개조식: ~개선/~단축/~확보), not a sentence ending in '다.'")


def _project_cases(data: dict, errors: list[str]) -> None:
    """With projects, every case sits under exactly one project; each `cases` key picks exactly one case."""
    projects = data.get("projects") or []
    if not projects:
        return
    titles = [c.get("title", "") for c in data.get("cases") or []]
    owner: dict[str, list[str]] = {t: [] for t in titles}
    for i, p in enumerate(projects):
        for key in p.get("cases") or []:
            hits = [t for t in titles if key in t]
            if len(hits) != 1:
                errors.append(f"projects[{i}].cases: {key!r} matches {len(hits)} case titles; it must match one")
            for t in hits:
                owner[t].append(p.get("name", str(i)))
    for t, names in owner.items():
        if len(names) != 1:
            errors.append(f"case {t!r}: under {len(names)} projects; list it in exactly one projects[].cases")


def check(kind: str, data: dict) -> list[str]:
    errors: list[str] = []
    _check(data, RESUME if kind == "resume" else PORTFOLIO, "", errors)
    if kind == "resume":
        _first_page(data, errors)
        _noun_endings(data, errors)
    else:
        _project_cases(data, errors)
    return errors
