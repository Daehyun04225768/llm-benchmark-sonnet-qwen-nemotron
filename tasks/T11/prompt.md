# T11. SQL
`input/schema.sql` 의 SQLite 스키마를 보고, 아래 요구를 만족하는 **SELECT 문 하나**를 `answer/query.sql` 에 저장하라.
- 대상: `orders.status = 'paid'` 이고 `order_date` 가 2025-01-01 ~ 2025-12-31 (양끝 포함) 인 주문
- 고객의 `city` 별로 주문액 합계가 큰 **상위 3개 도시**
- 출력 컬럼(이름·순서 고정): `city`, `total_amount`(주문액 합), `order_count`(주문 건수)
- `total_amount` 내림차순

---
**제출 규칙 (모든 환경 공통)**
- 결과는 작업 폴더의 `answer/` 아래 지정된 파일명으로 저장한다.
- 파일을 직접 쓸 수 없는 환경이면 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 파일 전체 내용을 출력한다.
- 설명은 최소화한다. 지정 파일 외 산출물은 채점하지 않는다.
- 코드는 Python 3 표준 라이브러리만 사용한다.
