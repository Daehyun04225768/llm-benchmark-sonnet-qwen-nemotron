# T18. SQL (윈도우 함수)
`input/schema.sql` 의 SQLite 스키마(SQLite 3.25+ 윈도우 함수 사용 가능)를 보고 **SELECT 문 하나**를 `answer/query.sql` 에 저장하라.
- 대상: `status = 'paid'` 인 주문만
- 고객별로 paid 주문을 `order_date`(같으면 `id`) 순으로 정렬했을 때 **연속한 두 주문 사이의 일수 간격**의 평균을 구한다 (`julianday` 차이)
- paid 주문이 3건 이상인 고객만 대상
- 출력 컬럼(이름·순서 고정): `customer_id`, `avg_gap_days`(평균 간격, `ROUND(..., 2)`), `paid_orders`(paid 주문 수)
- `avg_gap_days`(반올림한 값) 오름차순, 동률이면 `customer_id` 오름차순, 상위 5명

---
**제출 규칙 (모든 환경 공통)**
- 결과는 작업 폴더의 `answer/` 아래 지정된 파일명으로 저장한다.
- 파일을 직접 쓸 수 없는 환경이면 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 파일 전체 내용을 출력한다.
- 설명은 최소화한다. 지정 파일 외 산출물은 채점하지 않는다.
- 코드는 Python 3 표준 라이브러리만 사용한다.
