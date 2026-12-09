# T04. 매출 집계 스크립트
`answer/report.py` 를 작성하라. `python report.py <csv경로>` 실행 시 stdout 에 **JSON 한 개**를 출력한다.
- CSV 열: `date,region,product,qty,unit_price` (`input/sales_sample.csv` 참고. 채점은 다른 데이터로 한다)
- `qty` 가 비어 있는 행은 집계에서 제외하고 그 개수를 `skipped_rows` 로 센다
- 매출 = `qty * unit_price` (정수)
- 출력 키: `by_region` {지역: 매출합}, `month_totals` {"YYYY-MM": 매출합}, `top_product` (매출 합이 가장 큰 상품명), `skipped_rows`

---
**제출 규칙 (모든 환경 공통)**
- 결과는 작업 폴더의 `answer/` 아래 지정된 파일명으로 저장한다.
- 파일을 직접 쓸 수 없는 환경이면 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 파일 전체 내용을 출력한다.
- 설명은 최소화한다. 지정 파일 외 산출물은 채점하지 않는다.
- 코드는 Python 3 표준 라이브러리만 사용한다.
