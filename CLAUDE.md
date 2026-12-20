# CV JD Tailor

공고별 이력서·포트폴리오를 만들고, 제출본과 근거를 관리하는 저장소다. 공고 작업은 `/tailor <공고 URL·텍스트·파일>`로 시작한다([tailor 스킬](.claude/skills/tailor/SKILL.md)).

## 사실 원천

- 유일한 사실 원천은 Notion `박건우 | Developer` 페이지와 그 아래 **성과 DB**다. 로컬에 별도 원장을 만들지 않는다.
  - 메인 페이지(`3c77caa087bd80ff9d73f63aeeebb4d7`): 기본정보, 기술 스택, 자기소개·서사, 경험 타임라인, 자격·어학·수상
  - 성과 DB(`43c7caa087bd814f8aaaeca2f1934c99`): 성과·트러블슈팅 하나가 카드 하나. 속성은 경험·유형·기여·검증 상태·공개 범위·기술·근거 링크, 본문은 상황→원인→판단→구현→결과(측정 조건)→표현→원본 자료
- Notion은 Composio CLI로 읽는다. `python3 .claude/skills/tailor/scripts/notion_snapshot.py`가 `.cache/notion/`에 읽기 전용 사본을 만든다. 사본은 손으로 고치지 않고, 사실을 고칠 때는 Notion을 고친다.
- 우선순위: 사용자의 최신 정정 > Notion > 그 밖의 모든 것. 이전 지원 산출물(`workflow/`)은 표현 참고일 뿐 사실 근거가 아니다.
- 사용자가 새 사실을 알려 주거나 정정하면, 지원 문서에만 반영하지 말고 Notion 카드 반영을 제안한다. 카드 확인·추가·수정은 `/card`([card 스킬](.claude/skills/card/SKILL.md))로 한다.

## 사실 규칙

- `검증 상태: 확인 필요` 카드의 수치는 쓰지 않는다. 카드의 동작·구현 사실은 카드가 정한 범위에서만 쓴다.
- 카드의 `쓰면 안 되는 표현`은 모든 산출물에 적용한다.
- 카드끼리 수치·원인·결과를 합치지 않는다. 카드 하나의 증거 사슬 안에서만 인과를 쓴다.
- 본인이 작성한 화면·API 계약·데이터 흐름·예외 처리·검증은 `구현·설계·개선`, 라이브러리·관리형 서비스 기본 기능은 `연동·설정·활용`으로 쓴다.
- 팀 결과(`기여: 팀 전체`)는 팀 성과로만 쓴다. PoC·교육 과제·실서비스를 구분한다.
- `공개 범위: 일반화 필요` 카드는 고객명·내부 식별자를 일반화한다.
- 근거가 없는 주장은 쓰지 않는다. 막히면 사용자에게 묻고, 답이 없으면 뺀다.
- 경험별 경계와 공식 명칭은 [candidate-rules.md](.claude/skills/tailor/references/candidate-rules.md)를 따른다.

## 폴더

| 경로 | 내용 | Git |
| --- | --- | --- |
| `workflow/지원전/{회사명}_{공고ID}/` | 작업 중인 지원. 최상위에는 `박건우_이력서.toml`(내용)과 빌드 결과(`.typ`, `.pdf`), 포트폴리오가 있으면 `박건우_포트폴리오.*`, 제출할 추가 파일만 둔다 | 제외 |
| `workflow/지원전/{폴더}/.작업자료/` | `{폴더명}_채용분석.md`, `{폴더명}_지원전략.md`, 온라인 입력 수정안 등 | 제외 |
| `workflow/지원후/` | 제출 확인 후 보관본. **수정·재생성·삭제 금지**. 지원 이력은 `00_지원이력.md` | 제외 |
| `workflow/00_제외공고_재지원금지.md` | 지원하지 않기로 한 공고와 재지원 금지 기록. 중복 확인 때 함께 본다 | 제외 |
| `workflow/00_공고후보.md` | 모아 둔 지원 후보 공고(마감·직무·경력 조건). 지원을 시작하면 `/tailor <URL>` | 제외 |
| `assets/` | 포트폴리오 사례모음(`portfolio/사례모음.toml`), 이력서 원본(`resume/`), 경험별 이미지(`code-sync/`, `dgm-unitone/`) | 제외 |
| `templates/` | 고정 양식(`resume.typ`, `portfolio.typ`), 데이터 예시(`*.example.toml`), 번들 글꼴(`fonts/`). 지원마다 고치지 않는다 | 포함 |
| `.claude/` | 스킬, 검토 에이전트, 검증 스크립트 | 포함 |
| `.cache/` | Notion 사본(`notion_snapshot.py`가 생성) | 제외 |

- 같은 공고는 기존 폴더를 다시 쓰고, 같은 회사의 다른 공고는 폴더를 나눈다. 이력서 파일명에 공고 ID나 상태를 넣지 않는다.
- 제출·외부 업로드는 사용자가 따로 요청할 때만 한다. 제출이 확인되면 `workflow/지원후/`로 옮기고 이력을 기록한다([ledger.md](.claude/skills/tailor/references/ledger.md)).

## 검증

```sh
python3 -m pip install --user --break-system-packages pypdf   # 처음 한 번 (Homebrew Python)
dir='workflow/지원전/회사명_공고ID'
python3 .claude/skills/tailor/scripts/check.py "$dir"   # 빌드 → 패키지 검사 → PDF 수치 대조 → 근거 카드 검사
python3 scripts/check_public_tree.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```

- 이력서·포트폴리오는 `.toml` 데이터만 쓴다. `.typ`는 `build.py`가 만드는 두 줄짜리 파일이고, 양식(`templates/*.typ`)은 지원마다 고치지 않는다. 레이아웃을 바꿔야 하면 사용자에게 묻고 양식 자체를 고친다.
- 글꼴은 `templates/fonts/`만 쓴다(`--ignore-system-fonts`). 어느 컴퓨터에서 빌드해도 같은 PDF가 나온다.
- 저장소를 고친 뒤에는 `git diff --check`와 공개 경계 검사를 실행한다. 실제 지원 자료가 Git 인덱스에 올라가면 안 된다.
