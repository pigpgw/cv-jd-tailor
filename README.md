# 이력서·포트폴리오 작업 공간

공고별 맞춤 이력서와 지원 자료를 Claude Code로 만드는 저장소입니다. 경력 사실은 Notion `박건우 | Developer` 페이지와 그 아래 **성과 DB**에서만 가져옵니다.

## 사용법

```sh
claude
> /tailor https://www.wanted.co.kr/wd/123456
```

`/tailor`는 공고 분석 → 체크리스트와 성과 카드 선택 → Typst 이력서 작성 → 자동 검증과 검토 에이전트 두 개의 검수를 차례로 진행합니다. 제출은 직접 합니다.

## 구성

| 경로 | 내용 |
| --- | --- |
| [CLAUDE.md](CLAUDE.md) | 사실 원천, 사실 규칙, 폴더 규칙, 검증 명령 |
| [.claude/skills/tailor/](.claude/skills/tailor/SKILL.md) | `/tailor` 스킬: 분석·작성·검수 기준과 스크립트 |
| [.claude/agents/](.claude/agents/) | `evidence-auditor`(카드 근거 대조), `recruiter-scan`(공고와 PDF만 보는 채용담당자 시선) |
| [templates/public/](templates/public/) | Typst 이력서·포트폴리오 양식 |
| [scripts/](scripts/) | 공개 경계 검사와 테스트 |

`workflow/`, `assets/`, `db/`, `tmp/`, `.cache/`는 개인 자료라 Git에 올리지 않습니다.

## 준비

- [Typst](https://typst.app), Python 3 + `pypdf` (`python3 -m pip install pypdf`)
- Composio CLI 로그인과 Notion 연결. 메인 페이지와 성과 DB가 Composio 연동에 공유돼 있어야 합니다.

## 스크립트

| 명령 | 하는 일 |
| --- | --- |
| `python3 .claude/skills/tailor/scripts/notion_snapshot.py` | Notion 메인 페이지와 성과 DB를 `.cache/notion/`에 읽기 전용으로 복사 |
| `python3 .claude/skills/tailor/scripts/validate_package.py --root <지원폴더> --require-pdf` | 파일 배치, 채용분석·지원전략 구조, PDF 텍스트, 금지 문구 검사 |
| `python3 .claude/skills/tailor/scripts/verify_claims.py <PDF>` | PDF의 모든 수치가 `확인됨` 카드나 메인 페이지에 있는지 대조 |
| `python3 scripts/check_public_tree.py` | 개인 자료가 Git 인덱스에 올라갔는지 검사 |
| `python3 -m unittest discover -s scripts -p 'test_*.py'` | 위 스크립트 테스트 |

## 포트폴리오

```sh
cd assets/portfolio
typst compile --font-path fonts main.typ 박건우_포트폴리오.pdf
```
