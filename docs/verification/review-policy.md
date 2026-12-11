# Codex 검증 정책 (codex-review-bridge 스킬이 설치한 기본 문서, 프로젝트에 맞게 고쳐 쓴다)

구현은 Claude가, 검증은 Codex가 맡는다. 사람이 결과를 복사하지 않도록 `npm run review:codex`가 검증과 판정 해석을 자동으로 처리한다.

## 실행

```bash
npm run review:codex -- --ticket T1 --base <기준SHA|EMPTY> --head <대상SHA> \
  --criteria-file docs/verification/criteria/T1.md --criteria-commit <기준커밋SHA> \
  [--tests-file <시험결과.txt>] [--unverified-file <미검증.txt>] [--spec-file <명세.md> --spec-sections "6.3 13"]
```

- 자동 티켓 검증은 `--criteria-file docs/verification/criteria/<티켓>.md`와 `--criteria-commit <SHA>`를 함께 받는다. 기준 파일은 **작업 트리가 아니라 그 커밋에서** 읽는다. 경로는 정확히 `docs/verification/criteria/<티켓>.md`이고, 커밋은 현재 이력(HEAD 조상)에 있어야 하며, 커밋 안의 파일은 일반 파일이어야 한다(심볼릭 링크 거부). 미추적·미커밋 기준 파일로는 게이트를 실행할 수 없다.
- 기준의 각 조건은 고정 ID `- [<티켓>-C<n>] 설명` 형식이다. ID 중복·다른 티켓 ID·ID 없음은 입력 오류(종료 코드 2)다. 결과의 `requirements_checked[].criterion_id` 집합이 기준 파일의 ID 집합과 **정확히 일치**해야 PASS 계열이 유효하다. 누락·중복·알 수 없는 ID는 INVALID(12)이며, 중복·미지 ID는 FAIL·BLOCKED에서도 무효다.
- 임시 텍스트 기준은 별도 수동 모드(`--ticket M-이름 --manual-criteria-text ...`)에서만 쓴다. 수동 모드는 게이트가 아니며 재시도 횟수와 검증 기록을 남기지 않는다.
- 명세 절(`--spec-file`, `--spec-sections`)은 작업 트리가 아니라 대상 SHA의 파일에서 읽는다. 파일이나 절이 없으면 입력 오류로 중단한다. 환경변수 `REVIEW_SPEC_FILE`로 기본 파일을 지정할 수 있다.
- 사전 단계(기준 읽기, git, diff, 프롬프트, 스냅샷, 스키마, 결과 디렉터리)가 하나라도 실패하면 Codex를 실행하지 않는다(`set -euo pipefail`).
- 재시도 초기화(`--reset`)는 이 스크립트에 없다. 사용자가 직접 터미널에서 `scripts/review-reset.sh <티켓>`을 실행해야 하며(TTY와 확인 문구 필요, 사용 이력과 이전 횟수가 `.codex-reviews/state/reset.log`에 남는다), npm 스크립트로 노출하지 않는다.
- 결과가 유효하면 `docs/verification/verdicts/<티켓>.json`(`ticket_id`, `reviewed_base_sha`, `reviewed_head_sha`, `verdict`, `verified_at`, `summary`, `criteria_path`, `criteria_commit`, `criteria_blob_sha`)을 쓴다.

## 보안 조건 (스크립트가 강제)

- `codex -a never exec --ephemeral --sandbox read-only --ignore-user-config --ignore-rules -C <루트>`
- 구조화 출력 `--output-schema`, 마지막 응답은 파일로 저장. 웹 검색은 켜지 않는다.
- 환경변수는 허용 목록(HOME, PATH, LANG 등)만 전달한다. 프로젝트 비밀값은 전달하지 않는다.
- 실행 전 스키마를 파싱·구조 검증하고, 상태·판정·실행 디렉터리에 쓸 수 있는지 확인한다. 하나라도 실패하면 Codex를 실행하지 않는다.
- 실행 전후 무결성 스냅샷(HEAD, 심볼릭 ref, 인덱스·작업 트리 diff, 상태, stash, 모든 ref의 SHA, 미추적 파일 내용)이 같아야 한다. 다르거나 스냅샷·해시 생성이 실패하면 결과를 버린다(종료 코드 14). 사전 스냅샷 실패는 Codex 실행 전에 중단한다.
- 모든 게이트 실행은 원자적 `mkdir` 전역 잠금(`.codex-reviews/state/review.lock`) 하나로 직렬화된다. 잠금이 이미 있으면 대기·회수 없이 즉시 종료 코드 11(BLOCKED 성격)로 중단하며 Codex를 실행하지 않는다. 자동 프로세스는 자기가 만든 잠금만 자기 종료 시 지운다. 죽은 프로세스가 남긴 잠금은 사용자 전용 `scripts/review-unlock.sh`(TTY + `UNLOCK` 입력, 로그 기록)로만 해제한다. 카운터와 verdict 파일은 임시 파일 교체로 원자적으로 쓴다.
- 결과와 스키마는 정확한 버전으로 고정한 표준 `ajv`로 검증한다. 손상된 중첩 스키마는 컴파일 단계에서 거부되어 Codex를 실행하지 않는다.
- detached HEAD는 정상 상태다. `symbolic-ref` 종료 코드 1(분리 HEAD)만 허용하고 다른 오류는 스냅샷 실패로 처리한다.
- 샌드박스 우회 옵션과 자동 승인 옵션은 쓰지 않는다. 시험이 이를 검사한다.

## 판정과 종료 코드

| verdict | 의미 | 종료 코드 | Claude 동작 |
|---|---|---|---|
| PASS | 발견 없음, 완료 조건 모두 확인 | 0 | 요약 기록, 다음 승인 티켓 가능 |
| PASS_WITH_FOLLOWUPS | P2·P3만 있고 핵심 조건 충족 | 0 | 후속 목록에 기록, 다음 티켓 가능 |
| FAIL | 완료 조건 미충족 또는 P0·P1 | 10 | 해당 티켓 수정 → 새 커밋 → 재검증 |
| BLOCKED | 외부 키·계정·사용자 결정 필요 | 11 | 자동 진행 중단, 필요한 결정만 질문 |
| (형식 오류·판정 불일치) | 결과 무효 | 12 | 재실행 1회 후에도 같으면 보고 |
| (잠금 존재) | 전역 잠금이 이미 있음 | 11 | 대기·회수 없이 중단, 해제는 사용자 전용 `review-unlock.sh` |
| (자동 반복 한도) | 같은 티켓의 FAIL 2회 후 3번째 실행 | 13 | 수정 시도 금지, 사용자에게 보고 |
| (검증 중 변경 감지) | Git 상태가 달라짐 | 14 | 결과 무효, 원인 보고 |

판정 일관성(`scripts/review-check.mjs`가 강제):
- PASS·PASS_WITH_FOLLOWUPS: `requirements_checked`가 1개 이상이고 모든 status가 `met`이어야 한다. 빈 목록, `not_met`, `not_verified`가 있으면 무효다.
- 확인하지 못한 이유가 외부 조건(키·계정·사용자 결정)이면 BLOCKED, 구현·증빙 부족이면 FAIL이다.
- PASS는 findings 0개, PASS_WITH_FOLLOWUPS는 P2·P3만(1건 이상). P0·P1이 있으면 FAIL만 허용한다.
- FAIL은 P0·P1, `not_met`, `not_verified` 중 근거가 있어야 한다.

## 자동 반복 제한

- 같은 티켓에서 FAIL이 2회 쌓이면 3번째 실행은 거부된다(종료 코드 13). 원인이 같든 다르든 자동 수정을 시도하지 않고 사용자에게 보고한다.
- PASS 계열 결과는 횟수를 초기화한다. 그 외 초기화는 사용자 전용 `scripts/review-reset.sh`뿐이다. 한계: 카운터는 로컬 무시 폴더의 파일이라 쓰기 권한이 있는 주체가 직접 지우는 것은 막지 못한다. 방어는 TTY 확인과 이력 기록, 그리고 규칙(Claude는 reset·카운터 파일 조작 금지)이다.

## 저장

- 원시 로그와 프롬프트: `.codex-reviews/` (Git 제외)
- 커밋하는 기록: `docs/verification/<티켓>-summary.md` (판정, 검토 SHA, 주요 발견, 시험, 남은 위험). 인증 정보·전체 모델 로그·세션 정보는 커밋하지 않는다.

## 주의

- 읽기 전용 샌드박스도 파일 읽기는 허용한다. 비밀 파일을 저장소 안에 두지 않는 것이 1차 방어다.
- Codex는 ChatGPT 계정 사용량을 소비한다. 한도 초과나 로그인 만료 시 BLOCKED 성격으로 중단된다.

## Claude 처리 규칙
종료 코드별 Claude의 처리 방식과 금지 사항은 저장소 루트 `CLAUDE.md`의 "Codex 검증 흐름" 절에 영구 규칙으로 정해져 있다. 사용자가 Claude와 Codex 사이로 내용을 복사하지 않도록 이 세션에서 전체 흐름을 처리한다.
