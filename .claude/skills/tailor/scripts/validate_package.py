#!/usr/bin/env python3
"""Audit an application package: file layout, analysis/strategy structure, TOML data, PDF text.

This is a mechanical gate, not a factuality or semantic-JD reviewer. It enforces explicit
claim exclusions recorded in each strategy; the review agents judge everything else.

  python3 .claude/skills/tailor/scripts/validate_package.py --root workflow/지원전/회사_공고ID --require-pdf
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - depends on local PDF runtime
    PdfReader = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import DOCS, stub  # noqa: E402
from doc_schema import ROOT, check as check_doc  # noqa: E402

KANA = re.compile(r"[\u3040-\u30ff]")
BAD_TEXT = re.compile(r"[\ufffd\u0000]")
CHECKLIST_TITLE = "JD 원문 원자 체크리스트"
DISPOSITIONS = {"직접 반영", "축소 반영", "전략 리스크", "제출 제외"}
ANALYSIS_SECTIONS = 8  # see references/analyze.md
MEMO_NAMES = re.compile(r"(채용분석|지원전략|근무조건확인|수정안|입력확인|공고원문)(?:[_. -]|$)")
DEFAULT_ROOT = ROOT / "workflow/지원전"


def read_pdf(path: Path) -> str:
    if PdfReader is None:
        raise RuntimeError("pypdf is required: python3 -m pip install --user pypdf")
    return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)


def squash(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣]", "", re.sub(r"[`*_#]", "", value))


def sections(text: str) -> dict[str, list[str]]:
    """Level-two headings and their lines, ignoring fenced code blocks."""
    result: dict[str, list[str]] = {}
    heading, fence = "", ""
    for line in text.splitlines():
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence_match:
            marker, tail = fence_match.groups()
            if not fence:
                fence = marker
            elif marker.startswith(fence) and not tail.strip():
                fence = ""
            continue
        if fence:
            continue
        if line.startswith("## "):
            heading = line[3:].strip()
            result.setdefault(heading, [])
        elif heading:
            result[heading].append(line)
    return result


def table_cells(line: str) -> list[str]:
    if not line.strip().startswith("|"):
        return []
    contents = line.strip()[1:]
    if contents.endswith("|") and not contents.endswith(r"\|"):
        contents = contents[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", contents)]


def validate_checklist(block: list[str]) -> list[str]:
    columns = ("ID", "공고 원문", "근거", "처리", "반영 위치 또는 제외 사유")
    rows = [cells for line in block if (cells := table_cells(line))]
    if not rows or any(rows[0].count(column) != 1 for column in columns):
        return ["JD checklist needs columns: " + ", ".join(columns)]
    header, *body = rows
    if not body or len(body[0]) != len(header) or not all(re.fullmatch(r":?-{3,}:?", c) for c in body[0]):
        return ["JD checklist needs a Markdown table divider"]
    if len(body) == 1:
        return ["JD checklist has no requirement rows"]
    seen: set[str] = set()
    errors: list[str] = []
    placeholders = {"", "-", "—", "…", "...", "TBD", "TODO"}
    for cells in body[1:]:
        if len(cells) != len(header):
            errors.append("JD checklist row has the wrong number of columns")
            continue
        atom, requirement, evidence, disposition, outcome = [
            cells[header.index(column)].strip("`").strip() for column in columns
        ]
        if not re.fullmatch(r"[RQPIC]\d+", atom):
            errors.append(f"invalid JD atom ID: {atom}")
        elif atom in seen:
            errors.append(f"duplicate JD atom ID: {atom}")
        seen.add(atom)
        if disposition not in DISPOSITIONS:
            errors.append(f"{atom}: invalid or missing disposition")
        if {requirement, evidence, outcome} & placeholders:
            errors.append(f"{atom}: missing JD text, evidence, or location/exclusion reason")
    return errors


def validate_analysis(text: str, folder: Path) -> list[str]:
    numbers = [
        int(match.group(1)) for heading in sections(text)
        if (match := re.match(r"(\d+)\.\s+\S", heading)) and match.group(1) != "0"
    ]
    errors = []
    if numbers != list(range(1, ANALYSIS_SECTIONS + 1)):
        errors.append(f"analysis must have the {ANALYSIS_SECTIONS} numbered sections in order")
    for label in ("회사", "직무", "공고 ID"):
        if not re.search(rf"(?m)^- {label}:[ \t]*[^\s{{].*$", text):
            errors.append(f"analysis missing metadata: {label}")
    posting_id = re.search(r"(?m)^- 공고 ID:[ \t]*(.+)$", text)
    if posting_id and not folder.name.endswith("_" + posting_id.group(1).strip()):
        errors.append("analysis posting ID differs from the folder")
    return errors


def validate_folder(folder: Path, require_pdf: bool, no_resume: bool) -> list[str]:
    errors: list[str] = []
    work = folder / ".작업자료"
    for item in sorted(folder.iterdir()):
        if item.is_file() and MEMO_NAMES.search(item.stem):
            errors.append(f"keep {item.name} inside .작업자료")
        if item.is_file() and "이력서" in item.stem and item.stem != "박건우_이력서":
            errors.append(f"noncanonical resume filename: {item.name}")

    analysis = work / f"{folder.name}_채용분석.md"
    if analysis.is_file():
        errors += validate_analysis(analysis.read_text(encoding="utf-8"), folder)
    else:
        errors.append(f"missing .작업자료/{analysis.name}")

    strategy = work / f"{folder.name}_지원전략.md"
    strategy_sections = sections(strategy.read_text(encoding="utf-8")) if strategy.is_file() else {}
    if not strategy.is_file():
        errors.append(f"missing .작업자료/{strategy.name}")
    else:
        errors += validate_checklist(strategy_sections.get(CHECKLIST_TITLE, []))
        for heading in ("사실·역할 경계", "제출 파일 구분"):
            if not any(line.strip() for line in strategy_sections.get(heading, [])):
                errors.append(f"strategy missing or empty {heading}")

    texts: dict[str, str] = {}
    for kind, (stem, *_rest) in DOCS.items():
        data_file = folder / f"{stem}.toml"
        if not data_file.is_file():
            if kind == "resume" and not no_resume:
                errors.append(f"missing {data_file.name}")
            continue
        try:
            data = tomllib.loads(data_file.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"{data_file.name}: TOML syntax error: {exc}")
            continue
        errors += [f"{data_file.name}: {issue}" for issue in check_doc(kind, data)]
        stub_file = folder / f"{stem}.typ"
        if not stub_file.is_file() or stub_file.read_text(encoding="utf-8") != stub(kind):
            errors.append(f"{stub_file.name} missing or edited by hand — run build.py, change only the .toml")
        pdf = folder / f"{stem}.pdf"
        if not pdf.is_file():
            if require_pdf:
                errors.append(f"missing {pdf.name}")
            continue
        try:
            text = read_pdf(pdf)
        except Exception as exc:  # report every affected file in one run
            errors.append(f"{pdf.name}: text extraction failed: {exc}")
            continue
        if BAD_TEXT.search(text) or KANA.search(text):
            errors.append(f"{pdf.name}: replacement, NUL or kana character in text")
        if len(text.strip()) < 100:
            errors.append(f"{pdf.name}: extracted text is unexpectedly short")
        texts[pdf.name] = squash(text)

    boundary = "\n".join(strategy_sections.get("사실·역할 경계", []))
    for phrase in re.findall(r"금지 문구:[ \t]*`?([^`\n;|]+)", boundary):
        needle = squash(phrase)
        for name, body in texts.items():
            if needle and needle in body:
                errors.append(f"forbidden phrase in {name}: {phrase.strip()[:70]}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="one application folder, or 지원전 to scan all")
    parser.add_argument("--require-pdf", action="store_true")
    parser.add_argument("--no-resume", action="store_true", help="online-form-only application without a resume")
    args = parser.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"ERROR application directory does not exist: {args.root}")
        return 2
    if root == DEFAULT_ROOT.resolve():
        folders = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    else:
        folders = [root]
    if not folders:
        print(f"ERROR no application folders under {args.root}")
        return 2

    errors = [f"{folder.name}: {issue}" for folder in folders
              for issue in validate_folder(folder, args.require_pdf, args.no_resume)]
    print(f"Applications scanned: {len(folders)} | Errors: {len(errors)}")
    for item in errors:
        print(f"ERROR {item}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
