#!/usr/bin/env python3
"""Build an application's resume/portfolio from TOML data with the fixed templates.

  python3 .claude/skills/tailor/scripts/build.py workflow/지원전/회사_공고ID

For each of 박건우_이력서.toml / 박건우_포트폴리오.toml found in the folder:
  1. check the data against the schema (doc_schema.py) and stop on any error
  2. (re)write the two-line .typ stub — never edit it by hand
  3. compile the PDF with the repo fonts only (identical output on every machine)
  4. render pages to .작업자료/render/*.png for visual review and report page counts
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_schema import ROOT, check  # noqa: E402

FONTS = ROOT / "templates/fonts"
DOCS = {
    "resume": ("박건우_이력서", "/templates/resume.typ", "resume", 2),
    "portfolio": ("박건우_포트폴리오", "/templates/portfolio.typ", "portfolio", 3),
}


def stub(kind: str) -> str:
    stem, template, func, _ = DOCS[kind]
    return f'#import "{template}": {func}\n#{func}(toml("{stem}.toml"))\n'


def typst(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["typst", "compile", "--root", str(ROOT), "--ignore-system-fonts", "--font-path", str(FONTS), *args],
        capture_output=True, text=True,
    )


def build(folder: Path, kind: str) -> list[str]:
    stem, _, _, max_pages = DOCS[kind]
    data_file = folder / f"{stem}.toml"
    try:
        data = tomllib.loads(data_file.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return [f"{data_file.name}: TOML syntax error: {exc}"]
    errors = [f"{data_file.name}: {issue}" for issue in check(kind, data)]
    if errors:
        return errors

    typ = folder / f"{stem}.typ"
    typ.write_text(stub(kind), encoding="utf-8")
    result = typst(str(typ), str(folder / f"{stem}.pdf"))
    if result.returncode:
        return [f"{stem}: compile failed\n{result.stderr.strip()}"]

    render = folder / ".작업자료" / "render"
    for old in render.glob(f"{stem}-*.png"):
        old.unlink()
    render.mkdir(parents=True, exist_ok=True)
    result = typst("--format", "png", "--ppi", "110", str(typ), str(render / f"{stem}-{{p}}.png"))
    if result.returncode:
        return [f"{stem}: render failed\n{result.stderr.strip()}"]
    pages = len(list(render.glob(f"{stem}-*.png")))
    print(f"OK {stem}.pdf · {pages} page(s) · render: {render.relative_to(ROOT)}")
    if max_pages and pages > max_pages:
        return [f"{stem}: {pages} pages (limit {max_pages}) — cut weaker bullets or cases, do not change the template"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    if shutil.which("typst") is None:
        print("ERROR typst not found")
        return 2
    kinds = [kind for kind, (stem, *_rest) in DOCS.items() if (folder / f"{stem}.toml").is_file()]
    if not kinds:
        print(f"ERROR no 박건우_이력서.toml or 박건우_포트폴리오.toml in {folder}")
        return 2
    errors = [issue for kind in kinds for issue in build(folder, kind)]
    for issue in errors:
        print(f"ERROR {issue}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
