#!/usr/bin/env python3
"""Run every mechanical gate for one application folder, in order.

  python3 .claude/skills/tailor/scripts/check.py workflow/지원전/회사_공고ID

1. build.py           TOML schema → PDF → page PNGs (resume ≤ 2 pages, portfolio ≤ 3)
2. validate_package   layout, analysis/strategy structure, stubs, PDF text, forbidden phrases
3. verify_claims      every number in each PDF exists in a 확인됨 card or the main page
4. check_cards        TOML `card` titles exist; cited cards' forbidden expressions and
                      internal identifiers are absent from the PDFs

Stops after a failed build (later steps would check stale PDFs). Exit 0 only if all pass.
The review agents (evidence-auditor, recruiter-scan) still run after this.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def run(name: str, *args: str) -> bool:
    print(f"\n== {name}", flush=True)
    result = subprocess.run([sys.executable, str(SCRIPTS / name), *args])
    return result.returncode == 0


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    folder = Path(sys.argv[1])
    if not run("build.py", str(folder)):
        print("\nFAIL build — fix the .toml and rerun")
        return 1
    ok = run("validate_package.py", "--root", str(folder), "--require-pdf")
    for pdf in sorted(folder.glob("박건우_*.pdf")):
        ok = run("verify_claims.py", str(pdf)) and ok
    ok = run("check_cards.py", str(folder)) and ok
    print("\nPASS all mechanical gates" if ok else "\nFAIL — see errors above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
