# Claude 작업 지침

<!-- codex-review-bridge:begin -->
## Codex 검증 흐름 (codex-review-bridge)

Claude는 구현자, Codex CLI는 읽기 전용 검증자다. 사용자가 둘 사이로 내용을 복사하지 않도록 **검증 흐름 전체를 이 세션에서 처리한다.**

1. 승인된 티켓만 구현·시험·커밋한다(제목에 `[Tn]`). 완료 조건은 구현 전에 `docs/verification/criteria/Tn.md`로 먼저 커밋해 고정한다(`- [Tn-C1] 설명` 형식).
2. 구현 커밋 뒤 `npm run review:codex -- --ticket Tn --base <SHA> --head <구현커밋> --criteria-file docs/verification/criteria/Tn.md --criteria-commit <기준문서커밋> --tests-file ... --unverified-file ...`를 실행한다(`package.json` 없는 프로젝트는 `bash scripts/codex-review.sh ...`).
3. Codex 결과 JSON(`.codex-reviews/<티켓>/<실행>/result.json`)과 종료 코드를 직접 읽고 처리한다.

| 코드 | 의미 | 처리 |
|---|---|---|
| 0 | PASS / PASS_WITH_FOLLOWUPS | verdict와 요약을 `[Tn]` 없는 제목으로 커밋, 결과와 다음 티켓 승인만 요청 |
| 10 | FAIL | 구현 결함이면 한 번 수정·시험·커밋·재검증. 정책·사업 판단이면 수정하지 말고 선택지만 질문 |
| 11 | BLOCKED(또는 잠금 존재) | 필요한 사용자 결정·인증만 질문 |
| 12 | INVALID | 하네스 입력·출력 문제를 한 번 고친 뒤 재실행 |
| 13 | 재시도 한도(FAIL 2회) | 자동 수정 중단. Codex를 수동(advisory) 모드로 한 번 호출해 대안을 정리하고 사용자에게 결정만 질문 |
| 14 | 무결성(검증 중 Git 변경) | 원인 확인 후 중단. Codex 데스크톱 앱의 `refs/codex/*` 체크포인트가 원인일 수 있다(앱을 닫고 재실행은 사용자 결정) |

금지: Codex 채팅으로 결과 복사를 요구하지 않기 / 사용자 결정 전에 기준(criteria) 바꾸기 / 재시도 카운터(`.codex-reviews/state`) 초기화·삭제(초기화는 사용자 전용 `scripts/review-reset.sh`, 잠금 해제는 `scripts/review-unlock.sh`) / push·배포·외부 서비스 변경 / `[Tn]` 구현 커밋 외 커밋 제목에 `[Tn]` 넣기 / 비밀값·`.codex-reviews` 원본 로그 커밋.

사용자 보고는 ① 구현 결과 ② Codex 판정 ③ 남은 위험 ④ 필요한 사용자 결정 한 가지만 간단히 한다. 자세한 정책: `docs/verification/review-policy.md`.
<!-- codex-review-bridge:end -->
