"""Exercise the repository's checks without real application data."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import os
import re
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".claude/skills/tailor/scripts"
VALIDATOR = SCRIPTS / "validate_package.py"
VERIFIER = SCRIPTS / "verify_claims.py"
BUILDER = SCRIPTS / "build.py"
PICKER = SCRIPTS / "pick_cases.py"


class PackageValidationTest(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(TemporaryDirectory())
        self.folder = Path(workspace) / "예시회사_12345"
        work = self.folder / ".작업자료"
        work.mkdir(parents=True)
        self.analysis = work / f"{self.folder.name}_채용분석.md"
        self.analysis.write_text(
            "# 공고 분석\n\n- 회사: 예시회사\n- 직무: 예시 개발자\n- 공고 ID: 12345\n\n"
            + "\n".join(f"## {i}. 분석\n근거" for i in range(1, 9)),
            encoding="utf-8",
        )
        self.strategy = work / f"{self.folder.name}_지원전략.md"

    def check_package(self, *options):
        return subprocess.run(
            [sys.executable, str(VALIDATOR), "--root", str(self.folder), *options],
            capture_output=True,
            text=True,
            check=False,
        )

    def write_strategy(self, rows):
        self.strategy.write_text(
            "## JD 원문 원자 체크리스트\n"
            "| ID | 공고 원문 | 근거 | 처리 | 반영 위치 또는 제외 사유 |\n"
            "| --- | --- | --- | --- | --- |\n"
            + "\n".join(rows)
            + "\n\n## 사실·역할 경계\n확인 범위\n\n## 제출 파일 구분\n온라인 입력\n",
            encoding="utf-8",
        )

    def test_form_only_package(self):
        self.write_strategy(["| R1 | 화면 개발 | 예시 근거 | 직접 반영 | 온라인 문항 1 |"])
        result = self.check_package("--no-resume")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_duplicate_and_unresolved_atoms(self):
        self.write_strategy([
            "| R1 | 화면 개발 | 예시 근거 | 직접 반영 | 온라인 문항 1 |",
            "| R1 | 배포 | 예시 근거 | 검토 중 | |",
        ])
        result = self.check_package("--no-resume")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("duplicate JD atom ID: R1", result.stdout)
        self.assertIn("invalid or missing disposition", result.stdout)
        self.assertIn("location/exclusion reason", result.stdout)

    def test_wrong_posting_and_misplaced_document(self):
        self.write_strategy(["| R1 | 화면 개발 | 예시 근거 | 직접 반영 | 온라인 문항 1 |"])
        self.analysis.write_text(
            self.analysis.read_text(encoding="utf-8").replace("12345", "54321"),
            encoding="utf-8",
        )
        shutil.copy(self.strategy, self.folder / self.strategy.name)
        result = self.check_package("--no-resume")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("posting ID differs", result.stdout)
        self.assertIn("inside .작업자료", result.stdout)


class VerifyClaimsTest(unittest.TestCase):
    def setUp(self):
        self.snapshot = Path(self.enterContext(TemporaryDirectory()))
        (self.snapshot / "cards").mkdir()
        (self.snapshot / "main.md").write_text("평점 3.66 / 4.5, 2,200시간 수료\n", encoding="utf-8")
        cards = [
            {"id": "a1", "title": "확인된 카드", "검증 상태": "확인됨", "body": "동시 주문 120/120 성공, p95 64.039ms"},
            {"id": "b2", "title": "확인 필요 카드", "검증 상태": "확인 필요", "body": "API 호출 44회에서 22회"},
        ]
        for card in cards:
            (self.snapshot / "cards" / f"{card['id']}.md").write_text(card.pop("body"), encoding="utf-8")
        (self.snapshot / "index.json").write_text(json.dumps({"cards": cards}, ensure_ascii=False), encoding="utf-8")

    def verify(self, text):
        doc = self.snapshot / "resume.typ"
        doc.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(VERIFIER), str(doc), "--snapshot", str(self.snapshot)],
            capture_output=True, text=True, check=False,
        )

    def test_verified_numbers_pass(self):
        result = self.verify("동시 주문 120 / 120 성공, p95 64.039ms, 2,200시간")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_unverified_and_unsupported_numbers_fail(self):
        result = self.verify("API 호출을 44회에서 22회로 줄이고 응답을 30% 단축")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("UNVERIFIED 44회", result.stdout)
        self.assertIn("UNSUPPORTED 30%", result.stdout)

    def test_number_only_in_the_original_text_counts(self):
        (self.snapshot / "raw").mkdir()
        (self.snapshot / "raw/a1.md").write_text("재시도 7회", encoding="utf-8")
        self.assertEqual(self.verify("재시도 7회").returncode, 0)

    def test_partial_number_is_not_a_match(self):
        result = self.verify("20/120 성공")
        self.assertEqual(result.returncode, 1, result.stdout)


@unittest.skipUnless(shutil.which("typst"), "typst not installed")
class BuildTest(unittest.TestCase):
    """The fixed templates must build from the example data, and bad data must stop the build."""

    def setUp(self):
        # Typst only reads files under --root, so the fixture lives in the ignored .cache folder.
        cache = ROOT / ".cache"
        cache.mkdir(exist_ok=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=cache)))
        for name, stem in (("resume", "박건우_이력서"), ("portfolio", "박건우_포트폴리오")):
            shutil.copy(ROOT / f"templates/{name}.example.toml", self.folder / f"{stem}.toml")

    def build(self):
        return subprocess.run([sys.executable, str(BUILDER), str(self.folder)], capture_output=True, text=True, check=False)

    def test_examples_build(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for stem in ("박건우_이력서", "박건우_포트폴리오"):
            self.assertTrue((self.folder / f"{stem}.pdf").is_file())
            self.assertTrue(list((self.folder / ".작업자료/render").glob(f"{stem}-*.png")))

    def test_typst_markup_and_stray_keys_fail(self):
        data = self.folder / "박건우_이력서.toml"
        text = data.read_text(encoding="utf-8").replace('label = "조회 성능"', 'label = "#strong[조회 성능]"')
        data.write_text(text + '\nrole2 = "x"\n', encoding="utf-8")
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Typst markup", result.stdout)
        self.assertIn("role2: unknown key", result.stdout)
        self.assertFalse((self.folder / "박건우_이력서.pdf").exists())


    def test_long_first_page_fails(self):
        data = self.folder / "박건우_이력서.toml"
        text = data.read_text(encoding="utf-8")
        long = "가" * 410
        text = text.replace(text[text.index("motivation = ["):text.index("]", text.index("motivation = [")) + 1], f'motivation = ["{long}"]')
        data.write_text(text, encoding="utf-8")
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("motivation: 410 chars", result.stdout)

    def test_sentence_ending_bullet_fails(self):
        data = self.folder / "박건우_이력서.toml"
        text = data.read_text(encoding="utf-8").replace('"*결과 제목*  예시 bullet"', '"*결과 제목*  예시 문장입니다."', 1)
        data.write_text(text, encoding="utf-8")
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("개조식", result.stdout)

    def test_bullet_link_is_clickable_and_not_counted(self):
        from pypdf import PdfReader
        url = "https://example.com/" + "a" * 130
        data = self.folder / "박건우_이력서.toml"
        text = data.read_text(encoding="utf-8").replace('"*결과 제목*  예시 bullet"', f'"*결과 제목*  예시 bullet [기술블로그]({url})"', 1)
        data.write_text(text, encoding="utf-8")
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pages = PdfReader(str(self.folder / "박건우_이력서.pdf")).pages
        links = [a.get_object().get("/A", {}).get("/URI") for p in pages for a in p.get("/Annots", [])]
        self.assertIn(url, links)
        self.assertNotIn("](", "".join(p.extract_text() for p in pages))


class PickCasesTest(unittest.TestCase):
    """Portfolio cases are copied verbatim from Notion cards, the AI case is forced in, and at most 8 fit."""

    def setUp(self):
        import tomllib
        self.tomllib = tomllib
        self.dir = Path(self.enterContext(TemporaryDirectory()))
        text = (ROOT / "templates/portfolio.example.toml").read_text(encoding="utf-8")
        example = tomllib.loads(text)["cases"][0]
        # A card holds one case without the [[cases]] wrapper; the card itself is the citation.
        block = text[text.index("\n[[cases]]") + len("\n[[cases]]"):].split("\n[[cases]]")[0]
        block = re.sub(r"^card = .*\n", "", block, flags=re.M).replace("[cases.", "[")
        self.cards = self.dir / "cards"
        self.cards.mkdir()
        self.cases = []
        for i, title in enumerate(["명세 기반 AI 개발 예시", *(f"사례 {n}" for n in range(1, 9))]):
            toml = block.replace(f'title = "{example["title"]}"', f'title = "{title}"', 1)
            self.write_card(i, toml)
            self.cases.append({**tomllib.loads(toml), "card": f"카드 {i}"})

    def write_card(self, i, toml):
        (self.cards / f"{i}.md").write_text(
            f"---\ntitle: 카드 {i}\n---\n## 상황\n본문\n## 포트폴리오 사례\n```toml\n{toml.strip()}\n```\n", encoding="utf-8")

    def pick(self, *cases):
        args = [sys.executable, str(PICKER), str(self.dir / "out"), "--cards", str(self.cards),
                "--role", "역할", "--headline", "제목", *getattr(self, "extra", [])]
        for case in cases:
            args += ["--case", case]
        return subprocess.run(args, capture_output=True, text=True, check=False)

    def test_ai_case_added_and_copied_verbatim(self):
        result = self.pick("사례 2")
        self.assertEqual(result.returncode, 0, result.stdout)
        out = self.tomllib.loads((self.dir / "out/박건우_포트폴리오.toml").read_text(encoding="utf-8"))
        self.assertEqual([c["title"] for c in out["cases"]], ["명세 기반 AI 개발 예시", "사례 2"])
        self.assertEqual(out["cases"][1], self.cases[2])

    def test_more_than_eight_cases_fail(self):
        result = self.pick(*(f"사례 {n}" for n in range(1, 9)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("at most 8", result.stdout)

    def test_projects_kept_when_repicking(self):
        out = self.dir / "out/박건우_포트폴리오.toml"
        self.pick("사례 2")
        text = out.read_text(encoding="utf-8")
        i = text.index("[[cases]]")
        project = '[[projects]]\ncard = "카드 2"\nname = "P"\nlabel = "L"\nperiod = "2025"\nintro = ["소개"]\ncontributions = ["기여"]\ncases = ["사례 2"]\n\n'
        out.write_text(text[:i] + project + text[i:], encoding="utf-8")
        self.pick("사례 2")
        self.assertEqual(self.tomllib.loads(out.read_text(encoding="utf-8"))["projects"][0]["cases"], ["사례 2"])

    def test_extra_card_is_cited_after_its_own(self):
        self.write_card(1, 'card = ["카드 3"]\n' + 'title = "사례 1"')
        self.pick("사례 1")
        out = self.tomllib.loads((self.dir / "out/박건우_포트폴리오.toml").read_text(encoding="utf-8"))
        self.assertEqual(out["cases"][1]["card"], ["카드 1", "카드 3"])

    def add_under_block(self, i, line):
        path = self.cards / f"{i}.md"
        path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")

    def test_picture_in_notion_section_is_used(self):
        self.add_under_block(1, r"![전 \~ 후](/.cache/notion-images/a.png)")
        self.pick("사례 1")
        out = self.tomllib.loads((self.dir / "out/박건우_포트폴리오.toml").read_text(encoding="utf-8"))
        self.assertEqual(out["cases"][1]["images"], [{"path": "/.cache/notion-images/a.png", "caption": "전 ~ 후"}])

    def test_picture_can_be_chosen_and_gif_is_skipped(self):
        path = self.cards / "1.md"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "본문\n", "본문\n![막대 비교](/x/bar.png)\n![움직임](/x/move.gif)\n"), encoding="utf-8")
        self.add_under_block(1, "![화면](/x/screen.png)")
        result = self.pick("사례 1")
        self.assertIn("* [사례 1] 화면", result.stdout)
        self.assertIn("  [사례 1] 막대 비교", result.stdout)
        self.assertNotIn("움직임", result.stdout)
        self.extra = ["--image", "사례 1", "막대"]
        self.pick("사례 1")
        out = self.tomllib.loads((self.dir / "out/박건우_포트폴리오.toml").read_text(encoding="utf-8"))
        self.assertEqual(out["cases"][1]["images"], [{"path": "/x/bar.png", "caption": "막대 비교"}])
        self.extra = ["--image", "사례 1", "움직임"]
        self.assertEqual(self.pick("사례 1").returncode, 2)

    def test_folder_picture_is_refused(self):
        self.write_card(1, 'title = "사례 1"\n[[images]]\npath = "/assets/a.png"')
        result = self.pick("사례 1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("카드 1", result.stdout)

    def test_broken_block_names_the_card(self):
        self.write_card(2, 'title = "사례 2')
        result = self.pick("사례 1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("카드 2", result.stdout)


class CardTextTest(unittest.TestCase):
    def test_forbidden_phrases_in_a_nested_list(self):
        sys.path.insert(0, str(SCRIPTS))
        from check_cards import forbidden_patterns
        text = '- 써도 되는 표현:\n\t- "좋음"\n- 쓰면 안 되는 표현:\n\t- "정확도 유지" (차이가 있음)\n\t- "메모리 N% 절감"\n## 다음\n\t- "무관"\n'
        self.assertEqual([p for p, _ in forbidden_patterns(text)], ["정확도 유지", "메모리 N% 절감"])

    def test_status_code_and_trailing_comma_are_not_values(self):
        sys.path.insert(0, str(SCRIPTS))
        from verify_claims import tokens
        self.assertEqual(tokens("5xx 오류, 정확도 12/24, 속도 3x"), ["12/24", "3x"])

    def test_document_text_is_not_its_own_evidence(self):
        sys.path.insert(0, str(SCRIPTS))
        from verify_claims import evidence
        text = "- 이력서 · AI: 11초\n## 결과\n22초 [글](https://x/33초)\n## 포트폴리오 사례\n```toml\n44초\n```\n"
        kept = evidence(text)
        self.assertIn("22초", kept)
        for number in ("11초", "33초", "44초"):
            self.assertNotIn(number, kept)


class DuplicateIdTest(unittest.TestCase):
    def test_posting_ids_skip_tracking_parameters(self):
        sys.path.insert(0, str(SCRIPTS))
        from check_duplicate import posting_ids
        self.assertEqual(posting_ids("https://www.saramin.co.kr/zf_user/jobs/view?rec_idx=55587432&utm_source=abc123"), {"55587432"})
        self.assertEqual(posting_ids("https://www.wanted.co.kr/wd/123456?ref=x99999"), {"123456"})
        self.assertEqual(posting_ids("131873"), {"131873"})


@unittest.skipUnless(shutil.which("typst"), "typst not installed")
class CheckCardsTest(unittest.TestCase):
    def test_card_reference_forbidden_phrase_and_identifier(self):
        (ROOT / ".cache").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as tmp:
            snap, folder = Path(tmp) / "notion", Path(tmp) / "예시_1"
            (snap / "cards").mkdir(parents=True)
            folder.mkdir()
            title = "진행 상태 표시 카드"
            (snap / "index.json").write_text(json.dumps({"cards": [
                {"id": "c1", "title": title, "검증 상태": "확인됨"}]}, ensure_ascii=False), encoding="utf-8")
            (snap / "cards" / "c1.md").write_text(
                '---\n## 표현\n- 쓰면 안 되는 표현: "이탈률 N% 감소", "문의 0건"\n', encoding="utf-8")
            data = (ROOT / "templates/resume.example.toml").read_text(encoding="utf-8")
            data = data.replace('text = "장시간 작업 요청 시 타임아웃 충돌 발생 → 요청 접수와 작업을 큐로 분리해 해결"',
                                'text = "진행 단계 표시로 이탈률 12% 감소, ACMEORG 저장소"', 1)
            data = data.replace('card = "예시 카드 제목"', f'card = "{title}"', 1)
            (folder / "박건우_이력서.toml").write_text(data, encoding="utf-8")
            (Path(tmp) / "blocklist.txt").write_text("# test\nACMEORG\n", encoding="utf-8")
            subprocess.run([sys.executable, str(SCRIPTS / "build.py"), str(folder)], check=True, capture_output=True)
            result = subprocess.run([sys.executable, str(SCRIPTS / "check_cards.py"), str(folder)],
                                    capture_output=True, text=True, env={**os.environ, "NOTION_SNAPSHOT": str(snap), "IDENTIFIER_BLOCKLIST": str(Path(tmp) / "blocklist.txt")})
            self.assertEqual(result.returncode, 1)
            self.assertIn("이탈률 N% 감소", result.stdout)
            self.assertIn("ACMEORG", result.stdout)
            self.assertIn("card not in snapshot: 예시 카드 제목", result.stdout)


class PublicTreeTest(unittest.TestCase):
    def test_force_added_private_file_fails_without_printing_filename(self):
        workspace = Path(self.enterContext(TemporaryDirectory()))
        script = workspace / "scripts/check_public_tree.py"
        script.parent.mkdir()
        shutil.copy(ROOT / "scripts/check_public_tree.py", script)
        subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
        (workspace / ".gitignore").write_text("workflow/\n", encoding="utf-8")
        private = workspace / "workflow/private-fixture.md"
        private.parent.mkdir()
        private.touch()

        clean = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)

        subprocess.run(["git", "add", "-f", "--", "workflow/private-fixture.md"], cwd=workspace, check=True)
        leaked = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        self.assertEqual(leaked.returncode, 1, leaked.stdout + leaked.stderr)
        self.assertNotIn(private.name, leaked.stdout + leaked.stderr)


class SnapshotSplitTest(unittest.TestCase):
    def test_toggles_leave_the_card_and_nothing_is_lost(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            from notion_snapshot import split_raw, summary
        finally:
            sys.path.remove(str(SCRIPTS))
        body = ("## 상황\n- 느렸다.\n## 표현\n- 써도 되는 표현\n<details>\n<summary>원문</summary>\n## 원문 제목\n\t코드\n</details>\n남은 줄\n</details>\n"
                "## 포트폴리오 사례\n끝\n")
        card, raw = split_raw("## 속성\n- 이력서 · FE: 문장\n" + body)
        self.assertNotIn("details", card)
        self.assertIn("남은 줄", raw)
        self.assertIn("## 포트폴리오 사례\n끝", card)
        text = summary({"title": "제목", "id": "a", "경험": "회사"}, card)
        for part in ("상황: 느렸다.", "이력서 · FE: 문장", "사례 있음"):
            self.assertIn(part, text)


class AppReviewsTest(unittest.TestCase):
    def test_reviews_and_replies_come_from_the_store_page(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            from app_reviews import parse
        finally:
            sys.path.remove(str(SCRIPTS))
        old = {"date": "2024-01-20T00:00:00Z", "rating": 5, "title": "느려요", "contents": "처음 열 때 느려요", "response": {"contents": "고치는 중"}}
        new = {"date": "2026-01-01T00:00:00Z", "rating": 3, "title": "광고", "contents": "광고가 길어요"}
        page = '<script id="serialized-server-data">' + json.dumps([{"a": old}, {"b": [new, old]}]) + "</script>"
        self.assertEqual([(r["date"], r["reply"]) for r in parse(page)], [("2026-01-01", ""), ("2024-01-20", "고치는 중")])
        with self.assertRaises(ValueError):
            parse("<html></html>")


class SnapshotVocabularyTest(unittest.TestCase):
    def test_unknown_values_are_reported(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            from notion_snapshot import unknown_values
        finally:
            sys.path.remove(str(SCRIPTS))
        cards = [
            {"title": "맞음", "유형": "성능 최적화", "기여": "팀 중 본인 주도"},
            {"title": "옛 값", "유형": "설계 결정", "기여": "단독"},
            {"title": "빈 값", "유형": "트러블슈팅"},
        ]
        self.assertEqual(
            unknown_values(cards),
            ["옛 값: 유형=설계 결정", "옛 값: 기여=단독", "빈 값: 기여=(비어 있음)"],
        )


if __name__ == "__main__":
    unittest.main()
