# T10. 로그 분석 스크립트
`answer/parse_log.py` 를 작성하라. `python parse_log.py <로그경로>` 실행 시 stdout 에 **JSON 한 개**를 출력한다.
- 정상 로그 한 줄 형식(공백 구분 7토큰): `IP 타임스탬프 METHOD PATH STATUS BYTES 지연ms` (예: `10.0.0.11 2025-03-01T00:00:07 GET /api/3 200 1234 56ms`, 샘플은 `input/access_sample.log`)
- 형식이 맞지 않는 비어있지 않은 줄은 `malformed` 로 센다 (빈 줄은 무시)
- 출력 키: `total`(정상 줄 수), `status_counts`({"200": n, ...}), `top_ip`(최다 요청 IP, 동률이면 IP 사전순 앞), `p95_latency_ms`(지연 오름차순 정렬 후 nearest-rank: 인덱스 ceil(0.95*n)-1), `error_rate_pct`(5xx 비율 %, 소수 둘째 자리 반올림), `malformed`

---
**제출 규칙 (모든 환경 공통)**
- 결과는 작업 폴더의 `answer/` 아래 지정된 파일명으로 저장한다.
- 파일을 직접 쓸 수 없는 환경이면 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 파일 전체 내용을 출력한다.
- 설명은 최소화한다. 지정 파일 외 산출물은 채점하지 않는다.
- 코드는 Python 3 표준 라이브러리만 사용한다.
