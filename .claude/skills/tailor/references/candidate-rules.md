# 지원자별 경계

Notion에서 옮겨 온, 경험을 쓸 때의 분류와 표현 경계다. 카드의 `쓰면 안 되는 표현`과 충돌하면 카드가 우선하고, 사용자의 최신 정정이 둘 다보다 우선한다.

## 경험 분류

| 경험 | 분류 | 주의 |
| --- | --- | --- |
| 디지엠유닛원(주) | 정규직 경력 (2025.07.01~2026.01.31) | 프비티와 CPPM을 나눠 쓴다. 독립 개인 프로젝트로 중복 기재하지 않는다 |
| CPPM | 디지엠유닛원 소속으로 참여한 LG CNS 고객 프로젝트 (2025.10~2025.12) | **LG CNS 재직 경력이 아니다.** AI 모델 개발이 아니라 AI 활용 서비스·Agent·업무지원 개발 |
| 프비티 | 디지엠유닛원 B2B SaaS (2025.07~2026.01) | 신규 구현 / 기존 프론트엔드 / 레거시 분석 대상 / 별도 자동응답 프로그램을 구분한다. 모든 기술을 한 코드베이스에 같이 쓴 것처럼 합치지 않는다 |
| 크래프톤 정글 6기 | 교육 (2,200시간, 수료) | 교육 과정과 최종 팀 프로젝트 Code Sync를 나눈다 |
| Code Sync | 크래프톤 정글 최종 팀 프로젝트, Frontend Engineer | 팀원이 작성한 기능(공유·투어·에러 바운더리 등)은 개인 구현으로 쓰지 않는다 |
| SKALA 4기 (Digital Audit 제외) | 교육 | **이력서에는 `activities`의 SKALA 한 줄만 쓰고 bullet을 붙이지 않는다.** 제목(굵게)은 공식 이름 "SKALA(SK AI Leader Academy) 4기"만, "SK AX 채용연계형 생성형 AI 서비스 개발 과정 · 960시간 · 수료"는 `summary`(회색)에 쓴다. 실습 내용은 `projects`·`evidence`·포트폴리오에도 넣지 않고, 회사 실무 경험으로 바꾸지 않는다. "과제"·"미니 프로젝트" 같은 말과 프로젝트명은 붙이지 않는다 |
| SKALA Digital Audit | SKALA 최종 팀 프로젝트 | SKALA에서 `projects`와 포트폴리오에 쓰는 유일한 경험 |
| 아티피셜 소사이어티, 퓨처 이모텍 | 단기 인턴 | 기간이 3주라 `career`가 아니라 `activities`에 "단기 인턴"으로 쓴다. 아티피셜 소사이어티는 "AI 시선추적 기반 독해력 향상 서비스의 AI 모델 성능 향상 지원"으로 쓴다. 지원 업무 범위를 넘겨 쓰지 않는다 |
| 조선대학교 | 학력 | 국제공동프로젝트(ICICT 2023) / 찾아줘 알약 / 암전이예측 캡스톤을 나눈다. AI헬스케어 융합전공은 "융합전공 이수"(복수전공 아님) |

## 표현 경계

- 사실 상태를 `구현 완료`·`PoC 검증`·`분석 완료`·`제안·설계`·`계획·목표`로 구분한다. 목표치·예상치를 완료 결과로 바꾸지 않는다.
- 클라우드·라이브러리 기능(Bedrock, OpenSearch, SQS, Lambda, API Gateway, Yjs, Monaco, WebRTC, GitHub API)은 `연동·구성·활용`으로 쓴다. 기능 자체를 새로 만들었다고 쓰지 않는다. "별도 충돌 해결 알고리즘을 개발했다"고 쓰지 않는다.
- 정성적 결과(예: 문의 감소)를 정량 수치로 바꾸지 않는다. 대표 요청 기준 시간을 평균으로 넓히지 않는다. 측정하지 않은 토큰·비용 절감을 수치로 쓰지 않는다. 설정값(debounce 300ms, 페이지 20개)을 성과처럼 쓰지 않는다.
- 측정 시점·조건이 다른 수치는 합치지 않는다(예: 당시 빌드 번들 크기와 현재 빌드 크기).
- 퍼블리싱 시간 단축은 퍼블리싱에만 쓰고, 개발 전반·팀 생산성 수치로 옮기지 않는다.
- `Guardrail`은 Amazon Bedrock Guardrails를 실제로 쓴 경우에만 서비스명으로 쓴다. 프롬프트 제어는 "Agent 지침, 검증 규칙, 재시도·종료 규칙"으로 쓴다.
- ICICT 2023: 국제학술대회 논문집 수록·포스터 발표다. 학술지 게재나 AI 모델 연구 경력으로 바꾸지 않는다. Table 1 수치는 기본 문구에 쓰지 않는다. 본인은 제3저자이자 교신저자.
- SKALA의 Newman 검증과 vLLM은 완료 경험으로 쓰지 않는다.
- SKALA 실습을 말할 때(면접·지원서 문항)의 한계: 결제는 모의 결제(실제 PG 연동 아님), 비동기 수집은 0.1초 대기로 흉내 낸 요청이라 "6.2초 → 0.6초"를 성과로 쓰지 않는다. 미리 집계한 뷰는 강의 자료에 있던 것이라 "직접 설계"라고 쓰지 않는다. SQL 개선 폭은 몇 ms라 수치를 쓰지 않는다.
- Docker/Kubernetes 수업은 직접 만든 산출물이 확인될 때만 쓴다.
- 날짜가 확인되지 않은 활동에 날짜를 만들지 않는다. 수상명·수여기관·날짜·교육시간은 제출 전에 상장·수료증 원문과 대조한다.
- 사내 코드 원문은 없다. 카드의 `재구성 코드`는 설명용이며 원본 코드처럼 인용하지 않는다.

## 문장 형식

- 경력·프로젝트 제목 아래에 기술 스택, 그 아래 옅은 색으로 "무엇인지" 한 문장.
- 누가 쓰는 서비스인지, 어떤 업무 흐름을 줄였는지, 본인이 다룬 화면·API·상태·데이터 흐름이 드러나게 쉬운 문장으로 쓴다.
- 근거 링크는 저장소 홈보다 파일·커밋·PR을 쓴다. 확인하지 않은 링크는 만들지 않는다.

## 공식 명칭

| 쓰지 않는 표기 | 쓰는 표기 |
| --- | --- |
| AWS Bedrock | Amazon Bedrock |
| Bedrock Agent 서비스 | Amazon Bedrock Agents (2026-09 AWS 문서 표기: Amazon Bedrock Agents Classic) |
| Bedrock Knowledge Base | Amazon Bedrock Knowledge Bases |
| Bedrock Multi-Agent | Amazon Bedrock Agents의 multi-agent collaboration |
| Bedrock Trace | Amazon Bedrock Agents Runtime의 trace event |
| AWS OpenSearch | Amazon OpenSearch Service |
| OpenSearch Serverless | Amazon OpenSearch Serverless |
| API Gateway WebSocket | Amazon API Gateway WebSocket API |
| SQS / DynamoDB / S3 / CloudWatch / IAM | Amazon SQS / Amazon DynamoDB / Amazon S3 / Amazon CloudWatch / AWS IAM |
| Express.js | Express |
| Restful API | REST API |
| subprocess library | Python `subprocess` 모듈 |
| arialabel | `aria-label` |
| Styled-Components | styled-components |


## 제출물에 쓰지 않는 식별자

`일반화 필요` 카드의 내부 식별자(회사 저장소·조직명, 고객 브랜드, 내부 Agent·인덱스·저장소 이름, 이슈 번호, 계정 ID)는 제출물에 쓰지 않는다. 목록은 개인 자료라 `assets/식별자_차단목록.txt`(Git 제외, 한 줄에 정규식 하나)에 두고, `check_cards.py`가 이력서·포트폴리오 PDF를 검사한다. 고객사명은 "○○ 고객 프로젝트"처럼 소속을 밝히는 문맥에서만 쓴다.

## 가치관·관심사

지원자가 직접 말한 것이다(2026-12-23). 지원동기에는 회사가 실제로 하는 일과 겹치는 것 **하나만** 쓰고, 여기 없는 가치관이나 취미는 지어내지 않는다.

| 가치관·관심사 | 겹치는 회사 |
| --- | --- |
| 많은 사람의 불편을 해결하는 것 | 이용자가 많은 앱·플랫폼·공공 서비스 |
| 함께 일하는 동료의 성장과 행복 | 모든 회사(마무리 문장에 쓴다) |
| 누군가의 생활을 편리하고 행복하게 하는 것 | 생활·교육·복지 서비스, 업무 도구 |
| 운동을 좋아함 | 운동·건강 서비스 |
| 이야기하는 것을 좋아함 | 커뮤니티·메신저·상담·고객 응대 서비스 |
| 내 사람들을 지키는 것 | 보안·안전·보험·의료 서비스 |
