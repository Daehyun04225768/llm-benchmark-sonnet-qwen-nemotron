"""결정적(seed 고정) 테스트 데이터 생성 + 기대값 계산. make_tasks.py(샘플)와 grade.py(숨김 데이터)가 공유."""
from __future__ import annotations
import collections, csv, datetime, io, math, random, sqlite3

# ---------- T04 sales ----------
REGIONS = ["서울", "부산", "대구", "광주", "대전"]
PRICE = {"노트북": 990000, "마우스": 25000, "키보드": 89000, "모니터": 150000, "웹캠": 39000, "헤드셋": 59000}


def gen_sales(seed, n):
    r = random.Random(seed)
    d0 = datetime.date(2025, 1, 1)
    rows = ["date,region,product,qty,unit_price"]
    for _ in range(n):
        d = d0 + datetime.timedelta(days=r.randrange(180))
        p = r.choice(list(PRICE))
        q = "" if r.random() < 0.05 else str(r.randint(1, 9))
        rows.append(f"{d.isoformat()},{r.choice(REGIONS)},{p},{q},{PRICE[p]}")
    return "\n".join(rows) + "\n"


def expected_sales(text):
    by, mon, prod, sk = collections.Counter(), collections.Counter(), collections.Counter(), 0
    for row in csv.DictReader(io.StringIO(text)):
        if not row["qty"]:
            sk += 1
            continue
        v = int(row["qty"]) * int(row["unit_price"])
        by[row["region"]] += v
        mon[row["date"][:7]] += v
        prod[row["product"]] += v
    return {"by_region": dict(by), "month_totals": dict(mon),
            "top_product": prod.most_common(1)[0][0], "skipped_rows": sk}


# ---------- T10 log ----------
IPS = [f"10.0.{i // 4}.{i % 4 + 10}" for i in range(12)]


def gen_log(seed, n):
    r = random.Random(seed)
    w = [12, 9, 8, 7, 6, 5, 5, 4, 3, 3, 2, 1]
    d0 = datetime.datetime(2025, 3, 1)
    lines = []
    for i in range(n):
        if r.random() < 0.03:
            lines.append(r.choice(["-- corrupted --", "10.0.0.1 incomplete line", "", "GET /x 200"]))
            continue
        ip = r.choices(IPS, w)[0]
        ts = (d0 + datetime.timedelta(seconds=i * 7)).strftime("%Y-%m-%dT%H:%M:%S")
        st = r.choices([200, 201, 301, 404, 500, 503], [70, 5, 5, 10, 7, 3])[0]
        lines.append(f"{ip} {ts} {r.choice(['GET', 'POST', 'PUT'])} /{r.choice(['api', 'img', 'login', 'search'])}/{r.randint(1, 99)} {st} {r.randint(100, 90000)} {r.randint(5, 2500)}ms")
    return "\n".join(lines) + "\n"


def expected_log(text):
    ok, bad = [], 0
    for ln in text.splitlines():
        if not ln.strip():
            continue
        t = ln.split()
        if len(t) == 7 and len(t[4]) == 3 and t[4].isdigit() and t[6].endswith("ms") and t[6][:-2].isdigit():
            ok.append(t)
        else:
            bad += 1
    n = len(ok)
    sc = collections.Counter(t[4] for t in ok)
    ips = collections.Counter(t[0] for t in ok)
    top = sorted(ips.items(), key=lambda x: (-x[1], x[0]))[0][0]
    lat = sorted(int(t[6][:-2]) for t in ok)
    return {"total": n, "status_counts": dict(sc), "top_ip": top,
            "p95_latency_ms": lat[math.ceil(0.95 * n) - 1],
            "error_rate_pct": round(sum(v for k, v in sc.items() if k.startswith("5")) / n * 100, 2),
            "malformed": bad}


# ---------- T11 sqlite ----------
CITIES = ["서울", "부산", "대구", "인천", "광주", "대전"]
SCHEMA = """CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, city TEXT, grade TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                    order_date TEXT, amount INTEGER, status TEXT);
"""
REF_SQL = """SELECT c.city AS city, SUM(o.amount) AS total_amount, COUNT(*) AS order_count
FROM orders o JOIN customers c ON c.id=o.customer_id
WHERE o.status='paid' AND o.order_date BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY c.city ORDER BY total_amount DESC LIMIT 3"""


def gen_db(seed):
    r = random.Random(seed)
    c = sqlite3.connect(":memory:")
    c.executescript(SCHEMA)
    for i in range(1, 61):
        c.execute("INSERT INTO customers VALUES(?,?,?,?)", (i, f"고객{i}", r.choice(CITIES), r.choice("ABC")))
    d0 = datetime.date(2024, 1, 1)
    for i in range(1, 801):
        d = d0 + datetime.timedelta(days=r.randrange(730))
        c.execute("INSERT INTO orders VALUES(?,?,?,?,?)",
                  (i, r.randint(1, 60), d.isoformat(), r.randint(1, 50) * 1000,
                   r.choices(["paid", "cancelled", "refunded"], [75, 15, 10])[0]))
    c.commit()
    return c


# ---------- T07 long document ----------
SUBJ = ["운영팀", "개발팀", "보안팀", "재무팀", "기획팀", "품질팀"]
VERB = ["점검을 마쳤다", "일정을 조정했다", "보고서를 제출했다", "회의를 진행했다", "자료를 갱신했다", "장비를 교체했다"]
OBJ = ["서버 설정", "분기 계획", "고객 응대 절차", "백업 체계", "출입 기록", "협력사 목록", "교육 일정"]


def gen_longdoc(seed=1, n=200):
    r = random.Random(seed)
    paras = [" ".join(f"{r.choice(SUBJ)}은 {r.choice(OBJ)}에 대한 {r.choice(VERB)}." for _ in range(3)) for _ in range(n)]
    warn = r.sample(range(n), r.randint(7, 12))
    for i in warn:
        paras[i] = "경고: " + paras[i]
    code = f"{r.choice('ABCDEFGH')}{r.choice('JKLMNPQR')}-{r.randint(1000, 9999)}-{r.choice('STUVWXYZ')}{r.choice('ABCDEFGH')}"
    date = f"2025-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}"
    amt = r.randint(120, 980)
    name = r.choice(["김서연", "박도현", "이하준", "최지우", "정민재"])
    pos = sorted(r.sample([i for i in range(n) if i not in warn], 4))
    facts = [f"[특별 기록] 사내 보안 점검 인증 코드는 {code} 이다.",
             f"[특별 기록] 서버실 이전 완료일은 {date} 로 확정되었다.",
             f"[특별 기록] 신규 협력 계약 금액은 {amt}억원 이다.",
             f"[특별 기록] 이번 프로젝트의 최종 책임자는 {name} 이다."]
    for p, f in zip(pos, facts):
        paras[p] += " " + f
    return "\n\n".join(paras) + "\n", {"q1": code, "q2": date, "q3": amt, "q4": name, "q5": len(warn)}


# ---------- T15 ledger (messy CSV) ----------
RATES = {"KRW": 1, "USD": 1352.35, "JPY": 9.07}
_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DESCS = ["점심, 식대", 'He said "hi" 구독료', "월급", "교통비", "병원\n진료비", "환불", "장비, 모니터 구입", "배당금"]


def gen_ledger(seed, n):
    r = random.Random(seed)
    d0 = datetime.date(2025, 1, 1)
    rows = ["date,desc,amount,currency"]
    for _ in range(n):
        d = d0 + datetime.timedelta(days=r.randrange(150))
        f = r.randrange(3)
        ds = [d.isoformat(), d.strftime("%d/%m/%Y"), f"{_MON[d.month - 1]} {d.day}, {d.year}"][f]
        x = r.random()
        if x < 0.03: ds = r.choice(["2025-13-40", "31/02/2025", "garbage"])
        cur = r.choices(["KRW", "USD", "JPY"], [5, 3, 2])[0]
        v = round(r.uniform(1, 5000), 2) if cur != "KRW" else r.randint(1000, 900000)
        neg = r.random() < 0.6
        s = f"{v:,.2f}" if r.random() < 0.5 and cur != "KRW" else (f"{v:,}" if cur == "KRW" else f"{v}")
        s = (f"({s})" if r.random() < 0.5 else f"-{s}") if neg else (f"+{s}" if r.random() < 0.2 else s)
        y = r.random()
        if y < 0.03: s = r.choice(["N/A", "12.3.4", "１２"])
        if r.random() < 0.02: cur = "EUR"
        desc = r.choice(DESCS).replace('"', '""')
        rows.append(f'"{ds}","{desc}","{s}",{cur}')
    return "\n".join(rows) + "\n"


def expected_ledger(text, rates):
    import re
    months, best, invalid = collections.Counter(), None, 0
    for row in csv.DictReader(io.StringIO(text, newline="")):
        dt = None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"):
            try: dt = datetime.datetime.strptime(row["date"], fmt).date(); break
            except ValueError: pass
        s = row["amount"].strip(); neg = False
        if s.startswith("(") and s.endswith(")"): neg, s = True, s[1:-1]
        s = s.replace(",", "")
        if dt is None or not re.fullmatch(r"[+-]?[0-9]+(\.[0-9]+)?", s) or row["currency"] not in rates:
            invalid += 1; continue
        v = float(s) * (-1 if neg else 1) * rates[row["currency"]]
        months[dt.strftime("%Y-%m")] += v
        if v < 0 and (best is None or v < best[0]): best = (v, row["desc"])
    return {"months": {k: round(v) for k, v in sorted(months.items())}, "largest_expense": best[1] if best else None, "invalid_rows": invalid}


# ---------- T16 event log (tracking state) ----------
NAMES = [s + g for s in "김이박최정강" for g in ["서연", "도현", "하준", "지우", "민재"]]
TEAMS = ["개발팀", "보안팀", "재무팀", "기획팀", "품질팀"]


def gen_events(seed=3, n=320):
    r = random.Random(seed)
    state, lines = {}, []
    t = datetime.datetime(2025, 1, 2, 9, 0)
    for _ in range(n):
        t += datetime.timedelta(minutes=r.randint(300, 2400))
        act = [k for k, v in state.items() if v]
        left = [k for k, v in state.items() if v is None]
        new = [k for k in NAMES if k not in state]
        x = r.random(); ts = t.strftime("%Y-%m-%d %H:%M")

        def move():
            p = r.choice(act); tm = r.choice([q for q in TEAMS if q != state[p]]); state[p] = tm
            lines.append(f"{ts} | 이동 | {p} | {tm}")
        if new and (len(act) < 8 or x < 0.08):
            p = r.choice(new); state[p] = r.choice(TEAMS); lines.append(f"{ts} | 입사 | {p} | {state[p]}")
        elif x < 0.75 and act: move()
        elif x < 0.88 and len(act) > 6:
            p = r.choice(act); state[p] = None; lines.append(f"{ts} | 퇴사 | {p}")
        elif left and x < 0.95:
            p = r.choice(left); state[p] = r.choice(TEAMS); lines.append(f"{ts} | 입사 | {p} | {state[p]}")
        elif act: move()
    r.shuffle(lines)
    return "\n".join(lines) + "\n"


def sim_events(text, cutoff=None):
    st, moves, rehired, left = {}, collections.Counter(), set(), set()
    for ln in sorted(l for l in text.splitlines() if l.strip()):
        p = [x.strip() for x in ln.split("|")]
        if cutoff and p[0][:10] > cutoff: break
        if p[1] == "입사":
            if p[2] in left: rehired.add(p[2])
            st[p[2]] = p[3]
        elif p[1] == "이동": st[p[2]] = p[3]; moves[p[2]] += 1
        else: st[p[2]] = None; left.add(p[2])
    return st, moves, rehired


def events_answers(text):
    st, moves, rehired = sim_events(text)
    mx = max(moves.values())
    top = sorted(k for k, v in moves.items() if v == mx)[0]
    act_top = sorted(((-moves[k], k) for k, v in st.items() if v))[0][1]
    lines = sorted(l for l in text.splitlines() if l.strip())
    cutoff = lines[len(lines) // 2][:10]
    st2, _, _ = sim_events(text, cutoff)
    ans = {"q1": st[act_top], "q2": sum(1 for v in st.values() if v == "개발팀"), "q3": top,
           "q4": len(rehired), "q5": sum(1 for v in st2.values() if v == "보안팀")}
    return ans, {"person": act_top, "cutoff": cutoff}


# ---------- T17 logic puzzle (cached) ----------
ATTR = {"이름": ["민수", "지영", "철수", "수진"], "색": ["빨강", "파랑", "초록", "노랑"],
        "동물": ["개", "고양이", "새", "물고기"], "음료": ["커피", "차", "우유", "주스"]}


def make_puzzle(seed=5):
    import itertools
    r = random.Random(seed)
    keys = list(ATTR)
    perms = list(itertools.permutations(range(4)))
    sol = {k: r.choice(perms) for k in keys}  # sol[k][value_index] = position
    items = [(k, i) for k in keys for i in range(4)]
    pos = lambda s, it: s[it[0]][it[1]]
    pool = []
    for a in items:
        for b in items:
            if a[0] >= b[0] and a != b and a[0] == b[0]: continue
            if a == b: continue
            pa, pb = pos(sol, a), pos(sol, b)
            tx = lambda it: f"[{it[0]}:{ATTR[it[0]][it[1]]}]"
            if a[0] != b[0] and a < b:
                if pa == pb: pool.append((f"{tx(a)}와(과) {tx(b)}은(는) 같은 집이다.", ("same", a, b)))
                else: pool.append((f"{tx(a)}와(과) {tx(b)}은(는) 같은 집이 아니다.", ("diff", a, b)))
            if a[0] != b[0]:
                if pa + 1 == pb: pool.append((f"{tx(a)}은(는) {tx(b)}의 바로 왼쪽 집이다.", ("left1", a, b)))
                if abs(pa - pb) == 1 and a < b: pool.append((f"{tx(a)}와(과) {tx(b)}은(는) 서로 이웃한 집이다.", ("nbr", a, b)))
                if pa < pb: pool.append((f"{tx(a)}은(는) {tx(b)}보다 왼쪽(바로 옆이 아니어도 됨)에 있다.", ("lt", a, b)))
        pool.append((f"{tx(a)}은(는) {pos(sol, a) + 1}번째 집이다.", ("at", a, pos(sol, a))))
    def ok(c, s):
        k = c[0]
        if k == "same": return pos(s, c[1]) == pos(s, c[2])
        if k == "diff": return pos(s, c[1]) != pos(s, c[2])
        if k == "left1": return pos(s, c[1]) + 1 == pos(s, c[2])
        if k == "nbr": return abs(pos(s, c[1]) - pos(s, c[2])) == 1
        if k == "lt": return pos(s, c[1]) < pos(s, c[2])
        return pos(s, c[1]) == c[2]
    cands = [dict(zip(keys, c)) for c in itertools.product(perms, repeat=4)]
    r.shuffle(pool)
    chosen, cur = [], cands
    for txt, c in pool:
        nxt = [s for s in cur if ok(c, s)]
        if len(nxt) < len(cur):
            chosen.append((txt, c)); cur = nxt
        if len(cur) == 1: break
    for ch in list(chosen):  # 중복 단서 제거
        rest = [c for c in chosen if c is not ch]
        if sum(1 for s in cands if all(ok(c[1], s) for c in rest)) == 1: chosen = rest
    assert sum(1 for s in cands if all(ok(c[1], s) for c in chosen)) == 1
    table = [{k: ATTR[k][[i for i in range(4) if sol[k][i] == p][0]] for k in keys} for p in range(4)]
    return {"clues": [t for t, _ in chosen], "solution": table}


def puzzle():
    import json, pathlib
    f = pathlib.Path(__file__).parent / "data" / "puzzle.json"
    if not f.exists():
        f.write_text(json.dumps(make_puzzle(), ensure_ascii=False, indent=1), encoding="utf-8")
    return json.loads(f.read_text(encoding="utf-8"))


# ---------- T18 SQL window ----------
REF_SQL2 = """WITH p AS (SELECT customer_id, order_date,
  LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, id) AS prev
  FROM orders WHERE status='paid'),
g AS (SELECT customer_id, julianday(order_date)-julianday(prev) AS gap FROM p WHERE prev IS NOT NULL)
SELECT customer_id, ROUND(AVG(gap),2) AS avg_gap_days, COUNT(*)+1 AS paid_orders
FROM g GROUP BY customer_id HAVING COUNT(*)>=2
ORDER BY avg_gap_days ASC, customer_id ASC LIMIT 5"""
