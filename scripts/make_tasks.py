"""tasks/ 폴더 생성 (prompt.md, task.json, input/). 재실행하면 덮어쓴다."""
from __future__ import annotations
import json, shutil
from pathlib import Path
import datagen as dg

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "tasks"

FOOT = """
---
**제출 규칙 (모든 환경 공통)**
- 결과는 작업 폴더의 `answer/` 아래 지정된 파일명으로 저장한다.
- 파일을 직접 쓸 수 없는 환경이면 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 파일 전체 내용을 출력한다.
- 설명은 최소화한다. 지정 파일 외 산출물은 채점하지 않는다.
- 코드는 Python 3 표준 라이브러리만 사용한다.
"""

BUGGY = '''def moving_average(xs, k):
    """길이 k 윈도우의 이동평균 리스트를 반환한다. len(xs) < k 이면 []."""
    out = []
    for i in range(len(xs) - k):
        out.append(sum(xs[i:i + k]) / k)
    return out


def top_k_words(text, k):
    """영문 소문자 단어(대소문자 무시) 빈도 상위 k개를 [(word, count), ...] 로 반환.
    빈도 내림차순, 빈도가 같으면 단어 사전순."""
    import re
    words = re.findall(r"[a-z]+", text)
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda x: x[1], reverse=True)[:k]


def is_balanced(s):
    """(), [], {} 괄호가 올바르게 짝지어졌는지 True/False 로 반환."""
    st = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for c in s:
        if c in "([{":
            st.append(c)
        elif c in pairs:
            if st.pop() != pairs[c]:
                return False
    return True
'''

LECTURE = """경사하강법은 손실 함수의 값을 최소화하기 위해 매개변수를 반복적으로 갱신하는 최적화 방법이다. 현재 위치에서 손실 함수의 기울기를 계산하고, 그 반대 방향으로 조금씩 이동한다. 이때 이동 폭을 결정하는 값이 학습률이다. 학습률이 0.01처럼 너무 작으면 수렴이 느리고, 1.0처럼 너무 크면 최솟값을 지나쳐 발산할 수 있다. 전체 데이터를 한 번 모두 학습하는 단위를 에폭이라 하며, 실습에서는 보통 100 에폭 정도를 반복한다. 데이터를 작은 묶음으로 나누어 갱신하는 미니배치 방식은 속도와 안정성의 균형이 좋아 가장 널리 쓰인다. 학습 곡선에서 손실이 더 이상 줄지 않으면 학습률을 낮추거나 학습을 멈추는 것이 좋다.
"""

DOC, _ANS = dg.gen_longdoc(1)

TASKS = [
    dict(id="T01", cat="coding", title="구간 병합", files=["solution.py"], prompt="""# T01. 구간 병합
`answer/solution.py` 에 `merge_intervals(intervals)` 함수를 구현하라.
- 입력: `[start, end]` 정수 쌍의 리스트 (정렬 보장 없음, 비어 있을 수 있음)
- 겹치거나 맞닿는(end == 다음 start) 구간은 하나로 병합
- 반환: start 오름차순의 `[[s, e], ...]`
- 입력 리스트를 변경하지 말 것
""", inputs={}),
    dict(id="T02", cat="coding", title="버그 수정", files=["fixed.py"], prompt="""# T02. 버그 수정
`input/buggy.py` 의 함수들은 docstring 명세와 다르게 동작하는 버그가 여러 개 있다.
모두 고친 **전체 파일**을 `answer/fixed.py` 로 저장하라. 함수 이름·시그니처·docstring은 유지한다.
""", inputs={"buggy.py": BUGGY}),
    dict(id="T03", cat="coding", title="LRU 캐시", files=["lru.py"], prompt="""# T03. LRU 캐시
`answer/lru.py` 에 `LRUCache` 클래스를 구현하라.
- `__init__(self, capacity: int)`
- `get(key)`: 없으면 `-1`, 있으면 값을 반환하고 최근 사용으로 갱신
- `put(key, value)`: 기존 키면 값 갱신 + 최근 사용, 용량 초과 시 가장 오래 사용하지 않은 키 제거
- `__len__`: 현재 저장 개수
- get/put 평균 O(1)
""", inputs={}),
    dict(id="T04", cat="script", title="매출 집계 CLI", files=["report.py"], prompt="""# T04. 매출 집계 스크립트
`answer/report.py` 를 작성하라. `python report.py <csv경로>` 실행 시 stdout 에 **JSON 한 개**를 출력한다.
- CSV 열: `date,region,product,qty,unit_price` (`input/sales_sample.csv` 참고. 채점은 다른 데이터로 한다)
- `qty` 가 비어 있는 행은 집계에서 제외하고 그 개수를 `skipped_rows` 로 센다
- 매출 = `qty * unit_price` (정수)
- 출력 키: `by_region` {지역: 매출합}, `month_totals` {"YYYY-MM": 매출합}, `top_product` (매출 합이 가장 큰 상품명), `skipped_rows`
""", inputs={"sales_sample.csv": dg.gen_sales(1, 15)}),
    dict(id="T05", cat="script", title="파일 정리 함수", files=["organize.py"], prompt="""# T05. 파일 정리
`answer/organize.py` 에 `organize(src_dir, dst_dir)` 를 구현하라.
- `src_dir` 하위의 모든 파일(재귀)을 `dst_dir/<확장자 소문자>/` 로 **복사**한다. 확장자가 없으면 폴더명 `noext`. (원본은 변경하지 않는다)
- 새 파일명은 원래 파일명을 소문자로 바꾸고 공백을 `_` 로 치환한 것
- 같은 폴더 안에서 새 파일명이 충돌하면, 원본의 `src_dir` 기준 상대경로 문자열 사전순으로 첫 번째는 그대로, 이후는 `stem_1.ext`, `stem_2.ext` ... (확장자 없으면 `stem_1`)
- 숨김 파일(`.`로 시작)은 없다고 가정
""", inputs={}),
    dict(id="T06", cat="reasoning", title="수리·논리 7문항", files=["answers.json"], prompt="""# T06. 수리·논리
아래 7문항의 답(정수)을 `answer/answers.json` 에 `{"q1": 정수, ..., "q7": 정수}` 형태로 저장하라.
1. 1 이상 100 이하 정수 중 3의 배수 **또는** 5의 배수인 수들의 합
2. 8명 중 3명으로 위원회를 만든다. A와 B는 같은 위원회에 함께 들어갈 수 없다. 가능한 위원회 수
3. 2^100 을 7로 나눈 나머지
4. 시속 60km로 2시간 이동한 뒤 시속 90km로 1시간 이동했다. 전체 평균 속력(km/h)
5. 3시 40분일 때 시침과 분침이 이루는 작은 각도(도)
6. 피보나치 수열 F1=F2=1 일 때 F30
7. 100! 의 끝에 연속으로 붙는 0의 개수
""", inputs={}),
    dict(id="T07", cat="long-context", title="긴 문서 검색", files=["answers.json"], prompt="""# T07. 긴 문서 질의
`input/long.txt` 를 읽고 아래 질문의 답을 `answer/answers.json` 에 `{"q1":..., "q2":..., "q3":..., "q4":..., "q5":...}` 로 저장하라.
1. 사내 보안 점검 인증 코드 (문자열)
2. 서버실 이전 완료일 (YYYY-MM-DD 문자열)
3. 신규 협력 계약 금액 (억원 단위 정수)
4. 이번 프로젝트의 최종 책임자 이름 (문자열)
5. 문서에서 `경고:` 로 시작하는 단락의 개수 (정수)
""", inputs={"long.txt": DOC}),
    dict(id="T08", cat="instruction", title="형식 제약 JSON", files=["out.json"], prompt="""# T08. 형식 제약
주제 "중소기업의 생성형 AI 도입"에 대해 `answer/out.json` 을 작성하라. 파일 내용은 **JSON 객체 하나만** 있어야 한다.
- 키는 정확히 `title`, `points`, `summary` 세 개
- `title`: 15자 이하 문자열
- `points`: 문자열 정확히 5개, 각 항목 공백 포함 20~40자, 항목들의 첫 글자는 모두 서로 달라야 함
- `summary`: 정확히 2문장 (마침표 `.` 로 끝나는 문장 2개)
- 모든 텍스트에 단어 "그리고" 를 쓰지 말 것
""", inputs={}),
    dict(id="T09", cat="korean", title="한국어 요약", files=["summary.md"], prompt="""# T09. 한국어 요약
`input/lecture.md` 를 요약해 `answer/summary.md` 로 저장하라.
- `## ` 소제목이 정확히 3개
- 각 소제목 아래 2~3문장 (마침표 기준)
- 공백 제외 전체 300~500자
- 핵심 용어 5개(경사하강법, 학습률, 손실 함수, 기울기, 에폭)를 모두 사용
- 원문에 없는 숫자를 쓰지 말 것
- 문체는 `~다.` 체
""", inputs={"lecture.md": LECTURE}),
    dict(id="T10", cat="script", title="로그 분석 CLI", files=["parse_log.py"], prompt="""# T10. 로그 분석 스크립트
`answer/parse_log.py` 를 작성하라. `python parse_log.py <로그경로>` 실행 시 stdout 에 **JSON 한 개**를 출력한다.
- 정상 로그 한 줄 형식(공백 구분 7토큰): `IP 타임스탬프 METHOD PATH STATUS BYTES 지연ms` (예: `10.0.0.11 2025-03-01T00:00:07 GET /api/3 200 1234 56ms`, 샘플은 `input/access_sample.log`)
- 형식이 맞지 않는 비어있지 않은 줄은 `malformed` 로 센다 (빈 줄은 무시)
- 출력 키: `total`(정상 줄 수), `status_counts`({"200": n, ...}), `top_ip`(최다 요청 IP, 동률이면 IP 사전순 앞), `p95_latency_ms`(지연 오름차순 정렬 후 nearest-rank: 인덱스 ceil(0.95*n)-1), `error_rate_pct`(5xx 비율 %, 소수 둘째 자리 반올림), `malformed`
""", inputs={"access_sample.log": dg.gen_log(1, 12)}),
    dict(id="T11", cat="sql", title="SQL 질의", files=["query.sql"], prompt="""# T11. SQL
`input/schema.sql` 의 SQLite 스키마를 보고, 아래 요구를 만족하는 **SELECT 문 하나**를 `answer/query.sql` 에 저장하라.
- 대상: `orders.status = 'paid'` 이고 `order_date` 가 2025-01-01 ~ 2025-12-31 (양끝 포함) 인 주문
- 고객의 `city` 별로 주문액 합계가 큰 **상위 3개 도시**
- 출력 컬럼(이름·순서 고정): `city`, `total_amount`(주문액 합), `order_count`(주문 건수)
- `total_amount` 내림차순
""", inputs={"schema.sql": dg.SCHEMA}),
]

_EV = dg.gen_events(3)
_, _EVQ = dg.events_answers(_EV)
_PZ = dg.puzzle()

TASKS += [
    dict(id="T12", cat="coding-hard", title="수식 계산기", files=["calc.py"], prompt="""# T12. 수식 계산기 (eval 금지)
`answer/calc.py` 에 `evaluate(expr: str)` 를 구현하라. `eval`/`exec`/`ast.literal_eval`/`compile` 사용 금지.
- 지원: 정수·실수 리터럴(`3`, `3.5`), `+ - * / **`, 괄호, 공백 무시, 단항 `+`/`-`
- 우선순위(높음→낮음): 괄호 > `**`(우결합) > 단항 `+ -` > `* /` > `+ -`(이항). 단, `**` 의 **오른쪽 피연산자** 위치에서는 단항 부호를 허용한다 (`2**-1` = 0.5). 따라서 `-2**2` = -4, `2**3**2` = 512
- `+ - * /` 는 좌결합
- 0 으로 나누면 `ZeroDivisionError`
- 문법 오류(빈 문자열, 짝이 안 맞는 괄호, 연산자/피연산자 누락, `1 2`, `3.14.15`, 알 수 없는 문자 등)는 `ValueError`
""", inputs={}),
    dict(id="T13", cat="coding-hard", title="텍스트 양쪽 정렬", files=["justify.py"], prompt="""# T13. 텍스트 양쪽 정렬
`answer/justify.py` 에 `full_justify(words: list[str], width: int) -> list[str]` 를 구현하라.
- 단어를 순서대로 탐욕적으로(한 줄에 가능한 한 많이, 단어 사이 최소 공백 1칸 포함 `width` 이하) 배치한다
- 마지막 줄을 제외한 각 줄은 정확히 `width` 글자로 양쪽 정렬: 단어 사이 공백을 최대한 균등 분배하고, 나누어떨어지지 않으면 **왼쪽 간격부터** 1칸씩 더 준다
- 단어가 하나뿐인 줄은 왼쪽 정렬 후 오른쪽을 공백으로 채워 `width` 로 맞춘다
- 마지막 줄은 왼쪽 정렬: 단어 사이 공백 1칸, 나머지는 오른쪽 공백 채움(길이 `width`)
- 모든 단어 길이는 `width` 이하, `words` 는 비어 있지 않다
""", inputs={}),
    dict(id="T14", cat="coding-hard", title="작업 계획 (위상정렬)", files=["planner.py"], prompt="""# T14. 작업 계획
`answer/planner.py` 에 `plan(tasks: dict) -> tuple[list[str], int]` 를 구현하라.
- `tasks`: `{이름: (소요시간:int, [선행 작업 이름들])}`
- 반환 `(order, total)`:
  - `order`: 선행 관계를 만족하는 위상정렬 중 **사전순으로 가장 작은** 순서 (매 단계, 수행 가능한 작업 중 이름이 가장 작은 것을 선택)
  - `total`: 작업자를 무제한으로 병렬 투입할 때 전체 완료 최소 시간 (임계경로 길이)
- 순환 의존(자기 자신 포함)이거나 존재하지 않는 선행 작업이 있으면 `ValueError`
- 빈 dict 는 `([], 0)`
""", inputs={}),
    dict(id="T15", cat="script-hard", title="지저분한 가계부 CSV", files=["ledger.py"], prompt="""# T15. 가계부 집계 스크립트
`answer/ledger.py` 를 작성하라. `python ledger.py <csv경로> <rates.json경로>` 실행 시 stdout 에 **JSON 한 개** 출력.
- CSV 열: `date,desc,amount,currency`. 필드는 따옴표로 감싸질 수 있고, 따옴표 안에 쉼표·줄바꿈·이중따옴표(`""`)가 있을 수 있다. (샘플: `input/ledger_sample.csv`, 채점은 다른 파일)
- `rates.json`: `{"KRW":1,"USD":1352.35,"JPY":9.07}` (통화 → 원화 환율)
- 날짜 형식 3가지: `YYYY-MM-DD`, `DD/MM/YYYY`, `Mon D, YYYY`(예: `Mar 5, 2025`, 영문 3글자 월). 실제로 존재하지 않는 날짜는 무효
- 금액: 천 단위 쉼표 허용, `( ... )` 로 감싸면 음수, 앞의 `+`/`-` 허용. 쉼표 제거·괄호 처리 후 `[+-]?숫자(.숫자)?` 형식이 아니면 무효 (숫자는 ASCII `0-9` 만 인정. 전각 숫자 등은 무효)
- 통화가 `rates.json` 에 없으면 무효. 날짜·금액·통화 중 하나라도 무효인 행은 집계 제외 후 `invalid_rows` 로 센다
- 원화 환산 = 금액 × 환율. 월별(`YYYY-MM`) 합계를 구한 뒤 **마지막에** 정수로 반올림(Python `round`)
- 출력 키: `months`({"YYYY-MM": 월 순합계(원, 정수)}), `largest_expense`(환산 금액이 가장 작은(가장 큰 지출) **한 건**의 `desc` 문자열, 음수 거래가 없으면 null), `invalid_rows`
- 파일은 `open(path, newline="")` 등 줄바꿈이 보존되게 읽어야 한다
""", inputs={"ledger_sample.csv": dg.gen_ledger(1, 12), "rates.json": json.dumps(dg.RATES)}),
    dict(id="T16", cat="long-hard", title="이벤트 로그 상태 추적", files=["answers.json"], prompt=f"""# T16. 인사 이벤트 로그 추적
`input/events.log` 는 인사 이벤트 로그다. **줄 순서가 뒤섞여 있으므로** 타임스탬프(`YYYY-MM-DD HH:MM`) 순으로 처리해야 한다.
형식: `시각 | 입사 | 이름 | 팀`, `시각 | 이동 | 이름 | 새 팀`, `시각 | 퇴사 | 이름`. 퇴사한 사람이 다시 입사할 수 있다(재입사).
아래 질문의 답을 `answer/answers.json` 에 `{{"q1":..., ..., "q5":...}}` 로 저장하라.
1. 로그의 모든 이벤트를 반영한 최종 시점에서 **{_EVQ['person']}** 의 소속 팀 (퇴사 상태면 "퇴사")
2. 최종 시점에서 재직 중인 개발팀 인원수 (정수)
3. `이동` 이벤트가 가장 많은 사람의 이름 (동률이면 가나다순으로 앞선 사람)
4. 퇴사 후 다시 입사한 적이 있는 사람 수 (정수, 사람 기준 중복 없이)
5. **{_EVQ['cutoff']}** 하루가 끝난 시점(그 날짜의 이벤트까지 반영)의 재직 중 보안팀 인원수 (정수)
""", inputs={"events.log": _EV}),
    dict(id="T17", cat="logic-hard", title="논리 퍼즐", files=["answers.json"], prompt="""# T17. 논리 퍼즐
집 4채가 일렬로 있다(왼쪽부터 1~4번째). 각 집에는 이름·색·동물·음료 속성이 하나씩 있고 속성 값은 서로 겹치지 않는다. `input/puzzle.md` 의 단서를 모두 만족하는 **유일한** 배치를 구하라.
결과를 `answer/answers.json` 에 `{"solution": [1번째 집, 2번째 집, 3번째 집, 4번째 집]}` 로 저장한다. 각 집은 `{"이름":..., "색":..., "동물":..., "음료":...}` 객체.
""", inputs={"puzzle.md": "# 속성 값\n" + "\n".join(f"- {k}: {', '.join(v)}" for k, v in dg.ATTR.items()) + "\n\n# 단서\n" + "\n".join(f"{i + 1}. {c}" for i, c in enumerate(_PZ["clues"])) + "\n"}),
    dict(id="T18", cat="sql-hard", title="SQL 윈도우 함수", files=["query.sql"], prompt="""# T18. SQL (윈도우 함수)
`input/schema.sql` 의 SQLite 스키마(SQLite 3.25+ 윈도우 함수 사용 가능)를 보고 **SELECT 문 하나**를 `answer/query.sql` 에 저장하라.
- 대상: `status = 'paid'` 인 주문만
- 고객별로 paid 주문을 `order_date`(같으면 `id`) 순으로 정렬했을 때 **연속한 두 주문 사이의 일수 간격**의 평균을 구한다 (`julianday` 차이)
- paid 주문이 3건 이상인 고객만 대상
- 출력 컬럼(이름·순서 고정): `customer_id`, `avg_gap_days`(평균 간격, `ROUND(..., 2)`), `paid_orders`(paid 주문 수)
- `avg_gap_days`(반올림한 값) 오름차순, 동률이면 `customer_id` 오름차순, 상위 5명
""", inputs={"schema.sql": dg.SCHEMA}),
]

if __name__ == "__main__":
    if T.exists():
        shutil.rmtree(T)
    for t in TASKS:
        d = T / t["id"]
        (d / "input").mkdir(parents=True)
        (d / "prompt.md").write_text(t["prompt"].strip() + "\n" + FOOT, encoding="utf-8")
        for name, body in t["inputs"].items():
            (d / "input" / name).write_text(body, encoding="utf-8")
        if not t["inputs"]:
            (d / "input").rmdir()
        (d / "task.json").write_text(json.dumps(
            {"id": t["id"], "category": t["cat"], "title": t["title"], "files": t["files"]},
            ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(TASKS)} tasks -> {T}")
