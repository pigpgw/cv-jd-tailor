#!/usr/bin/env python3
"""Audit an application package: file layout, analysis/strategy structure, PDF text.

This is a mechanical gate, not a factuality or semantic-JD reviewer. It enforces
explicit claim exclusions recorded in each strategy, but every remaining claim
and checklist-to-resume mapping still requires human review.
"""

from __future__ import annotations

import argparse
import re
import tomllib
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - depends on local PDF runtime
    PdfReader = None


KANA = re.compile(r"[\u3040-\u30ff]")
BAD_TEXT = re.compile(r"[\ufffd\u0000]")
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import stub  # noqa: E402
from doc_schema import check as check_doc  # noqa: E402
RESUME_NAMES = ("박건우_이력서.toml", "박건우_이력서.typ", "박건우_이력서.pdf")
CHECKLIST_TITLE = "JD 원문 원자 체크리스트"
DISPOSITIONS = {"직접 반영", "축소 반영", "전략 리스크", "제출 제외"}
ANALYSIS_SECTIONS = 8  # see references/analyze.md; legacy packages use 12
MEMO_NAMES = re.compile(r"(채용분석|지원전략|근무조건확인|수정안|입력확인)(?:[_. -]|$)")


def is_resume_file(path: Path) -> bool:
    return path.is_file() and path.suffix in {".toml", ".typ", ".pdf"} and (
        "이력서" in path.stem and not MEMO_NAMES.search(path.stem)
    )


def read_pdf(path: Path) -> str:
    if PdfReader is None:
        raise RuntimeError("pypdf is required to extract final PDF text")
    return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)


def normalize_for_crosswalk(value: str) -> str:
    value = re.sub(r"[`*_#]", "", value)
    return re.sub(r"[^0-9A-Za-z가-힣]", "", value)


def typst_argument_has_bullets(source: str, name: str) -> bool:
    match = re.search(rf"\b{name}:\s*\[([\s\S]*?)\n\s*\](?:,|\n)", source)
    return bool(match and re.search(r"^\s*-\s+", match.group(1), flags=re.MULTILINE))


def sections(text: str) -> dict[str, list[str]]:
    """Read level-two headings and their lines outside fenced code examples."""
    result: dict[str, list[str]] = {}
    heading = ""
    fence = ""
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
    if not body or len(body[0]) != len(header) or not all(
        re.fullmatch(r":?-{3,}:?", cell) for cell in body[0]
    ):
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


def validate_analysis(text: str, folder: Path, legacy: bool) -> list[str]:
    numbers = [
        int(match.group(1))
        for heading in sections(text)
        if (match := re.match(r"(\d+)\.\s+\S", heading)) and match.group(1) != "0"
    ]
    errors = []
    expected = list(range(1, 13)) if legacy else list(range(1, ANALYSIS_SECTIONS + 1))
    if numbers != expected:
        errors.append(f"analysis must have the {len(expected)} numbered sections in order")
    if not legacy:
        for label in ("회사", "직무", "공고 ID"):
            if not re.search(rf"(?m)^- {label}:[ \t]*[^\s{{].*$", text):
                errors.append(f"analysis missing metadata: {label}")
        posting_id = re.search(r"(?m)^- 공고 ID:[ \t]*(.+)$", text)
        if posting_id and not folder.name.endswith("_" + posting_id.group(1).strip()):
            errors.append("analysis posting ID differs from the folder")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "workflow/지원전")
    parser.add_argument("--include-closed", action="store_true")
    parser.add_argument("--require-pdf", action="store_true")
    parser.add_argument("--require-work-materials", action="store_true")
    parser.add_argument("--legacy-strategy", action="store_true", help="Audit older packages without enforcing the current checklist table")
    parser.add_argument("--no-resume", action="store_true", help="Check analysis and strategy for a single form-only application")
    args = parser.parse_args()

    if not args.root.is_dir():
        print(f"ERROR application directory does not exist: {args.root}")
        return 2

    skipped: list[Path] = []
    if args.no_resume and args.root.resolve() == (ROOT / "workflow/지원전").resolve():
        parser.error("--no-resume requires --root for one form-only application")
    if args.no_resume or any(is_resume_file(item) for item in args.root.iterdir()):
        folders = [args.root]
    else:
        # A supplied package must fail on missing canonical filenames even
        # when both are absent. Custom collections with resume files still work.
        if args.root.resolve() != (ROOT / "workflow/지원전").resolve() and not any(
            child.is_dir() and any(is_resume_file(item) for item in child.iterdir())
            for child in args.root.iterdir()
        ):
            folders = [args.root]
        else:
            folders = []
            for candidate in sorted(args.root.iterdir()):
                if not candidate.is_dir() or candidate.name.startswith("."):
                    continue
                if not args.include_closed and candidate.name == "_마감":
                    continue
                if any(is_resume_file(item) for item in candidate.iterdir()):
                    folders.append(candidate)
                else:
                    skipped.append(candidate)
    if not folders:
        print(f"ERROR no resume packages: {args.root}")
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    for folder in folders:
        typ = folder / "박건우_이력서.typ"
        work_materials = folder / ".작업자료"
        strategy = work_materials / f"{folder.name}_지원전략.md"
        pdf = folder / "박건우_이력서.pdf"
        analysis = work_materials / f"{folder.name}_채용분석.md"
        if not work_materials.is_dir() and args.legacy_strategy and not args.require_work_materials:
            strategy = folder / strategy.name
            analysis = folder / analysis.name
        else:
            for item in sorted(folder.iterdir()):
                if item.is_file() and MEMO_NAMES.search(item.stem):
                    errors.append(f"{folder.name}: keep {item.name} inside .작업자료")
        for artifact in folder.iterdir():
            if is_resume_file(artifact) and artifact.name not in RESUME_NAMES:
                errors.append(f"{folder.name}: noncanonical resume filename: {artifact.name}")

        if not analysis.is_file():
            errors.append(f"{folder.name}: missing {analysis.name}")
        else:
            errors.extend(
                f"{folder.name}: {issue}" for issue in validate_analysis(
                    analysis.read_text(encoding="utf-8"), folder, args.legacy_strategy
                )
            )

        strategy_text = strategy.read_text(encoding="utf-8") if strategy.is_file() else None
        strategy_sections = sections(strategy_text or "")
        if strategy_text is None:
            errors.append(f"{folder.name}: missing {strategy.name}")
        elif args.legacy_strategy:
            warnings.append(f"{folder.name}: current JD checklist contract was not checked")
            if CHECKLIST_TITLE not in strategy_text:
                errors.append(f"{folder.name}: missing {CHECKLIST_TITLE}")
        else:
            errors.extend(
                f"{folder.name}: {issue}" for issue in validate_checklist(
                    strategy_sections.get(CHECKLIST_TITLE, [])
                )
            )
        if strategy_text is not None:
            for heading in ("사실·역할 경계", "제출 파일 구분"):
                if not any(line.strip() for line in strategy_sections.get(heading, [])):
                    errors.append(f"{folder.name}: strategy missing or empty {heading}")

        is_resume = not args.no_resume or typ.is_file() or pdf.is_file()
        if is_resume and not typ.is_file():
            errors.append(f"{folder.name}: missing {typ.name}")
        source = typ.read_text(encoding="utf-8") if typ.is_file() else ""
        intro_typ = folder / "박건우_자기소개서.typ"
        intro_pdf = folder / "박건우_자기소개서.pdf"
        scan_texts = {}
        if typ.is_file():
            scan_texts["resume Typst"] = source
        for kind, stem in (("resume", "박건우_이력서"), ("portfolio", "박건우_포트폴리오")):
            data_file = folder / f"{stem}.toml"
            if not data_file.is_file():
                continue
            try:
                data = tomllib.loads(data_file.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as exc:
                errors.append(f"{folder.name}: {data_file.name}: TOML syntax error: {exc}")
                continue
            errors.extend(f"{folder.name}: {data_file.name}: {issue}" for issue in check_doc(kind, data))
            stub_file = folder / f"{stem}.typ"
            if not stub_file.is_file() or stub_file.read_text(encoding="utf-8") != stub(kind):
                errors.append(f"{folder.name}: {stub_file.name} was edited by hand — run build.py, change only the .toml")
        templated = (folder / "박건우_이력서.toml").is_file()
        if typ.is_file() and not templated:
            warnings.append(f"{folder.name}: legacy hand-written Typst resume (no 박건우_이력서.toml)")
            required_fact_args = ("education", "military", "certifications", "language", "awards")
            for name in required_fact_args:
                if not re.search(rf"\b{name}:\s*\[", source):
                    errors.append(f"{folder.name}: resume missing separate {name} block")
            for name in ("certifications", "awards"):
                if not typst_argument_has_bullets(source, name):
                    errors.append(f"{folder.name}: {name} must be a vertical bullet list")
        if BAD_TEXT.search(source):
            errors.append(f"{folder.name}: replacement/NUL character in Typst")
        hits = sorted(set(KANA.findall(source)))
        if hits:
            errors.append(f"{folder.name}: Japanese kana in Typst: {''.join(hits)}")
        if is_resume and args.require_pdf and not pdf.is_file():
            errors.append(f"{folder.name}: missing {pdf.name}")
        if pdf.is_file():
            try:
                rendered = read_pdf(pdf)
            except Exception as exc:  # report all affected files in one run
                errors.append(f"{folder.name}: PDF extraction failed: {exc}")
            else:
                scan_texts["resume PDF"] = rendered
                if BAD_TEXT.search(rendered):
                    errors.append(f"{folder.name}: replacement/NUL character in PDF text")
                pdf_hits = sorted(set(KANA.findall(rendered)))
                if pdf_hits:
                    errors.append(f"{folder.name}: Japanese kana in PDF text: {''.join(pdf_hits)}")
                if len(rendered.strip()) < 100:
                    errors.append(f"{folder.name}: extracted PDF text is unexpectedly short")
                fact_headings = ("학력", "병역", "자격", "어학", "수상")
                normalized_rendered = normalize_for_crosswalk(rendered)
                missing_fact_headings = [heading for heading in fact_headings if heading not in normalized_rendered]
                if missing_fact_headings:
                    errors.append(
                        f"{folder.name}: PDF missing separate fact sections: {','.join(missing_fact_headings)}"
                    )
        if intro_typ.is_file():
            scan_texts["self-introduction Typst"] = intro_typ.read_text(encoding="utf-8")
            if args.require_pdf and not intro_pdf.is_file():
                errors.append(f"{folder.name}: missing {intro_pdf.name} for existing self-introduction Typst")
        if intro_pdf.is_file():
            try:
                scan_texts["self-introduction PDF"] = read_pdf(intro_pdf)
            except Exception as exc:
                errors.append(f"{folder.name}: self-introduction PDF extraction failed: {exc}")
        for label, body in scan_texts.items():
            if label.startswith("self-introduction"):
                if BAD_TEXT.search(body) or KANA.search(body):
                    errors.append(f"{folder.name}: invalid characters in {label}")
                if label.endswith("PDF") and len(body.strip()) < 100:
                    errors.append(f"{folder.name}: extracted {label} text is unexpectedly short")

        boundary = "\n".join(strategy_sections.get("사실·역할 경계", []))
        forbidden = re.findall(r"금지 문구:[ \t]*`?([^`\n;|]+)", boundary)
        normalized_texts = {label: normalize_for_crosswalk(body) for label, body in scan_texts.items()}
        for phrase in forbidden:
            needle = normalize_for_crosswalk(phrase)
            for label, body in normalized_texts.items():
                if needle and needle in body:
                    errors.append(f"{folder.name}: forbidden phrase in {label}: {phrase.strip()[:70]}")

        if args.legacy_strategy and is_resume and strategy_text is not None:
            block = strategy_sections.get("JD별 직접 대조 문구 (전면 재생성본)", [])
            if not any("최종 이력서 문구" in line for line in block):
                errors.append(f"{folder.name}: legacy strategy lacks current-resume wording crosswalk")
            pdf_text = normalized_texts.get("resume PDF")
            if pdf_text is not None:
                for line in block:
                    cells = table_cells(line)
                    if len(cells) != 2 or "최종 이력서 문구" in cells:
                        continue
                    excerpt = normalize_for_crosswalk(cells[1])
                    if len(excerpt) >= 24 and excerpt[:32] not in pdf_text:
                        errors.append(f"{folder.name}: crosswalk excerpt not found in extracted resume PDF: {cells[1][:70]}")

    print(f"Applications scanned: {len(folders)}")
    if skipped:
        print("Skipped folders without a resume: " + ", ".join(folder.name for folder in skipped))
    print(f"Errors: {len(errors)} | Review warnings: {len(warnings)}")
    for item in errors:
        print(f"ERROR {item}")
    for item in warnings:
        print(f"REVIEW {item}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
