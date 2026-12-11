<!-- codex-review-bridge:begin -->
# 검증자(Codex) 규칙

이 파일은 코드 검증자(Codex CLI)가 따를 저장소 규칙만 담는다. 구현자(Claude)용 규칙은 `CLAUDE.md`와 `docs/verification/review-policy.md`를 본다.

- 구현 기준은 프롬프트가 인용하는 완료 조건(`docs/verification/criteria/<티켓>.md`)이다. 각 조건의 ID(`<티켓>-C<n>`)마다 `requirements_checked` 항목을 정확히 하나씩 낸다.
- 검증자는 코드·문서·Git 상태를 수정하지 않는다. commit, push, stash, checkout, 파일 쓰기를 하지 않는다.
- 프롬프트가 지정한 기준 SHA와 대상 SHA 사이의 변경만 검토한다. 저장소 전체를 다시 설계하지 않는다.
- P0·P1은 차단이다. P0·P1이 하나라도 있으면 PASS를 내지 않는다.
- 확인하지 못한 항목을 통과로 표시하지 않는다. 실행하지 못한 시험은 `tests_not_checked`, 남은 위험은 `residual_risks`에 쓴다.
- 환경변수, 인증 파일, `~/.codex` 내용 등 비밀값을 읽거나 출력하지 않는다.
- production 배포, DNS, 결제, 이메일 발송, 광고, 외부 네트워크 접근을 하지 않는다.
- 최종 응답은 지정된 JSON Schema 형식만 낸다.
<!-- codex-review-bridge:end -->
