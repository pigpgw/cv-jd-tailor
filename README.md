# 이력서·포트폴리오 작업 공간

공고별 맞춤 이력서와 지원 자료를 Claude Code로 만드는 저장소입니다. 경력 사실은 Notion `박건우 | Developer` 페이지와 그 아래 **성과 DB**에서만 가져옵니다.

## 사용법

```sh
claude
> /tailor https://www.wanted.co.kr/wd/123456   # 공고 맞춤 이력서·포트폴리오
> /card                                      # 확인 필요 카드 인터뷰, 새 성과 카드 추가
```

`/tailor`는 공고 분석 → 체크리스트와 성과 카드 선택 → 이력서 데이터(TOML) 작성과 고정 양식 빌드 → 자동 검증과 검토 에이전트 두 개의 검수를 차례로 진행합니다. 제출은 직접 합니다.

## 구성

| 경로 | 내용 |
| --- | --- |
| [CLAUDE.md](CLAUDE.md) | 사실 원천, 사실 규칙, 폴더 규칙, 검증 명령 |
| [.claude/skills/tailor/](.claude/skills/tailor/SKILL.md) | `/tailor` 스킬: 분석·작성·검수 기준과 스크립트 |
| [.claude/skills/card/](.claude/skills/card/SKILL.md) | `/card` 스킬: 성과 카드를 한 질문씩 인터뷰해 확정하고 Notion에 반영 |
| [.claude/agents/](.claude/agents/) | `evidence-auditor`(카드 근거 대조), `recruiter-scan`(공고와 PDF만 보는 채용담당자 시선) |
| [templates/](templates/) | 고정 Typst 양식, TOML 데이터 예시, 번들 글꼴 |
| [scripts/](scripts/) | 공개 경계 검사와 테스트 |

`workflow/`, `assets/`, `.cache/`는 개인 자료라 Git에 올리지 않습니다.

## 준비

- [Typst](https://typst.app), Python 3 + `pypdf` (`python3 -m pip install --user pypdf`, Homebrew Python이면 `--break-system-packages` 추가)
- Composio CLI 로그인과 Notion 연결. 메인 페이지와 성과 DB가 Composio 연동에 공유돼 있어야 합니다.

## 스크립트

| 명령 | 하는 일 |
| --- | --- |
| `python3 .claude/skills/tailor/scripts/check_duplicate.py <URL·ID> --company <회사>` | 지원 이력·제외 목록·폴더에서 같은 공고 찾기 |
| `python3 .claude/skills/tailor/scripts/check.py <지원폴더>` | 빌드 → 패키지 검사 → PDF 수치 대조 → 근거 카드 검사를 한 번에 |
| `python3 .claude/skills/tailor/scripts/archive.py <지원폴더> --date .. --role .. --url .. --platform ..` | 제출 확인 후 이력 행 추가와 `지원후` 이동 |
| `python3 .claude/skills/tailor/scripts/notion_snapshot.py` | Notion 메인 페이지와 성과 DB를 `.cache/notion/`에 읽기 전용으로 복사. 요약(`summary.md`)·카드 본문(`cards/`)·긴 원문(`raw/`)으로 나누고 그림도 내려받음 |
| `python3 .claude/skills/tailor/scripts/build.py <지원폴더>` | `박건우_이력서.toml`·`박건우_포트폴리오.toml`을 검사하고 고정 양식으로 PDF·PNG 생성 |
| `python3 .claude/skills/tailor/scripts/pick_cases.py <지원폴더> --role .. --headline .. --case ..` | Notion 성과 카드의 「포트폴리오 사례」를 골라 공고용 `박건우_포트폴리오.toml` 생성(최대 3개, AI 활용 사례 자동 포함) |
| `python3 .claude/skills/tailor/scripts/validate_package.py --root <지원폴더> --require-pdf` | 파일 배치, 채용분석·지원전략 구조, PDF 텍스트, 금지 문구 검사 |
| `python3 .claude/skills/tailor/scripts/check_cards.py <지원폴더>` | TOML의 `card` 제목이 Notion에 있는지, 인용한 카드의 쓰면 안 되는 표현·내부 식별자가 PDF에 없는지 |
| `python3 .claude/skills/tailor/scripts/verify_claims.py <PDF>` | PDF의 모든 수치가 `확인됨` 카드나 메인 페이지에 있는지 대조 |
| `python3 scripts/check_public_tree.py` | 개인 자료가 Git 인덱스에 올라갔는지 검사 |
| `python3 -m unittest discover -s scripts -p 'test_*.py'` | 위 스크립트 테스트 |

## 양식을 바꾸려면

레이아웃은 `templates/resume.typ`, `templates/portfolio.typ` 한 곳에서만 고칩니다. 바꾼 뒤 예시 데이터로 빌드해 확인합니다.

```sh
mkdir -p .cache/tpl && cp templates/resume.example.toml .cache/tpl/박건우_이력서.toml
python3 .claude/skills/tailor/scripts/build.py .cache/tpl
```
