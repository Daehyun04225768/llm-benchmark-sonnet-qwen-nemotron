"""채점기 검증용 정답(oracle) 제출물 생성 → runs/reference/oracle. 모두 1.0 이 나와야 채점기가 정상."""
from __future__ import annotations
import json
from pathlib import Path
from prepare import prepare, ROOT
import datagen as dg

SOL = {
"T01/solution.py": '''def merge_intervals(intervals):
    out = []
    for s, e in sorted([list(p) for p in intervals]):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
''',
"T02/fixed.py": '''import re
def moving_average(xs, k):
    return [sum(xs[i:i + k]) / k for i in range(len(xs) - k + 1)]

def top_k_words(text, k):
    c = {}
    for w in re.findall(r"[a-z]+", text.lower()):
        c[w] = c.get(w, 0) + 1
    return sorted(c.items(), key=lambda x: (-x[1], x[0]))[:k]

def is_balanced(s):
    st = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for ch in s:
        if ch in "([{":
            st.append(ch)
        elif ch in pairs:
            if not st or st.pop() != pairs[ch]:
                return False
    return not st
''',
"T03/lru.py": '''from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity):
        self.c = capacity; self.d = OrderedDict()
    def get(self, key):
        if key not in self.d: return -1
        self.d.move_to_end(key); return self.d[key]
    def put(self, key, value):
        self.d[key] = value; self.d.move_to_end(key)
        if len(self.d) > self.c: self.d.popitem(last=False)
    def __len__(self): return len(self.d)
''',
"T04/report.py": '''import csv, json, sys, collections
by, mon, prod, sk = collections.Counter(), collections.Counter(), collections.Counter(), 0
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    if not r["qty"]: sk += 1; continue
    v = int(r["qty"]) * int(r["unit_price"])
    by[r["region"]] += v; mon[r["date"][:7]] += v; prod[r["product"]] += v
print(json.dumps({"by_region": by, "month_totals": mon, "top_product": prod.most_common(1)[0][0], "skipped_rows": sk}, ensure_ascii=False))
''',
"T05/organize.py": '''import os, shutil
def organize(src_dir, dst_dir):
    g = {}
    for root, _, fs in os.walk(src_dir):
        for f in fs:
            rel = os.path.relpath(os.path.join(root, f), src_dir)
            n = f.lower().replace(" ", "_"); st, ext = os.path.splitext(n)
            g.setdefault((ext[1:] or "noext", n), []).append(rel)
    for (folder, n), rels in g.items():
        st, ext = os.path.splitext(n)
        os.makedirs(os.path.join(dst_dir, folder), exist_ok=True)
        for k, rel in enumerate(sorted(rels)):
            shutil.copy(os.path.join(src_dir, rel), os.path.join(dst_dir, folder, n if k == 0 else f"{st}_{k}{ext}"))
''',
"T06/answers.json": json.dumps({"q1": sum(i for i in range(1, 101) if i % 3 == 0 or i % 5 == 0), "q2": 50, "q3": pow(2, 100, 7), "q4": 70, "q5": 130, "q6": 832040, "q7": 24}),
"T07/answers.json": json.dumps(dg.gen_longdoc(1)[1], ensure_ascii=False),
"T08/out.json": json.dumps({"title": "중소기업 AI 도입", "points": ["반복 업무를 자동화해 인력 부담을 줄인다", "문서 초안 작성 속도가 크게 빨라진다", "고객 문의 응대 품질을 일정하게 유지한다", "데이터 분석 역량을 낮은 비용으로 확보한다", "신규 서비스 아이디어를 빠르게 검증한다"], "summary": "생성형 AI는 중소기업의 생산성을 높인다. 다만 도입 전에 보안과 비용을 점검해야 한다."}, ensure_ascii=False),
"T09/summary.md": "## 경사하강법의 원리\n경사하강법은 손실 함수를 최소화하도록 매개변수를 반복해서 갱신하는 방법이다. 현재 위치의 기울기를 구한 뒤 반대 방향으로 조금씩 이동하면서 최적의 지점을 찾아간다. 이 과정을 충분히 반복하면 손실이 점차 줄어들고 모델의 예측 성능이 안정적으로 좋아지는 것을 확인할 수 있다.\n\n## 학습률과 에폭\n이동 폭을 정하는 값이 학습률이며 너무 작으면 수렴이 느리고 너무 크면 최솟값을 지나쳐 발산할 수 있다. 전체 데이터를 한 번 학습하는 단위는 에폭이고 실습에서는 100 에폭 정도를 반복한다.\n\n## 실전 운용\n작은 묶음으로 나누어 갱신하는 미니배치 방식은 속도와 안정성의 균형이 좋아 가장 널리 쓰인다. 학습 곡선을 계속 관찰하다가 손실이 더 줄지 않으면 학습률을 낮추거나 학습을 멈추는 것이 좋다.\n",
"T10/parse_log.py": '''import sys, json, math, collections
ok, bad = [], 0
for ln in open(sys.argv[1], encoding="utf-8"):
    if not ln.strip(): continue
    t = ln.split()
    if len(t) == 7 and len(t[4]) == 3 and t[4].isdigit() and t[6].endswith("ms") and t[6][:-2].isdigit(): ok.append(t)
    else: bad += 1
n = len(ok); sc = collections.Counter(t[4] for t in ok); ips = collections.Counter(t[0] for t in ok)
lat = sorted(int(t[6][:-2]) for t in ok)
print(json.dumps({"total": n, "status_counts": sc, "top_ip": sorted(ips.items(), key=lambda x: (-x[1], x[0]))[0][0],
  "p95_latency_ms": lat[math.ceil(0.95 * n) - 1], "error_rate_pct": round(sum(v for k, v in sc.items() if k[0] == "5") / n * 100, 2), "malformed": bad}))
''',
"T11/query.sql": dg.REF_SQL + ";\n",
}

SOL.update({
"T12/calc.py": """import re
def evaluate(expr):
    toks = re.findall(r"\\d+\\.?\\d*|\\.\\d+|\\*\\*|[-+*/()]|\\S", expr)
    for t in toks:
        if not re.fullmatch(r"\\d+\\.?\\d*|\\.\\d+|\\*\\*|[-+*/()]", t): raise ValueError(t)
    pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def eat(): pos[0] += 1; return toks[pos[0] - 1]
    def expr_():
        v = term()
        while peek() in ("+", "-"):
            o = eat(); r = term(); v = v + r if o == "+" else v - r
        return v
    def term():
        v = unary()
        while peek() in ("*", "/"):
            o = eat(); r = unary()
            if o == "/":
                if r == 0: raise ZeroDivisionError
                v = v / r
            else: v = v * r
        return v
    def unary():
        if peek() in ("+", "-"):
            o = eat(); v = unary(); return -v if o == "-" else v
        return power()
    def power():
        b = atom()
        if peek() == "**":
            eat(); e = unary_exp(); return b ** e
        return b
    def unary_exp():
        if peek() in ("+", "-"):
            o = eat(); v = unary_exp(); return -v if o == "-" else v
        return power()
    def atom():
        t = peek()
        if t is None: raise ValueError("eof")
        if t == "(":
            eat(); v = expr_()
            if peek() != ")": raise ValueError(")")
            eat(); return v
        if re.fullmatch(r"\\d+\\.?\\d*|\\.\\d+", t):
            eat(); return float(t) if "." in t else int(t)
        raise ValueError(t)
    v = expr_()
    if pos[0] != len(toks): raise ValueError("trailing")
    return v
""",
"T13/justify.py": """def full_justify(words, width):
    out, cur, ln = [], [], 0
    for w in words:
        if cur and ln + len(w) + len(cur) > width:
            gaps = len(cur) - 1
            if gaps == 0: out.append(cur[0].ljust(width))
            else:
                sp, ex = divmod(width - ln, gaps)
                out.append("".join(c + " " * (sp + (1 if i < ex else 0)) for i, c in enumerate(cur[:-1])) + cur[-1])
            cur, ln = [], 0
        cur.append(w); ln += len(w)
    out.append(" ".join(cur).ljust(width))
    return out
""",
"T14/planner.py": """import heapq
def plan(tasks):
    for n, (d, deps) in tasks.items():
        for x in deps:
            if x not in tasks: raise ValueError(x)
    indeg = {n: len(set(v[1])) for n, v in tasks.items()}
    rev = {n: [] for n in tasks}
    for n, (d, deps) in tasks.items():
        for x in set(deps): rev[x].append(n)
    h = [n for n, k in indeg.items() if k == 0]; heapq.heapify(h)
    order, fin = [], {}
    while h:
        n = heapq.heappop(h); order.append(n)
        fin[n] = tasks[n][0] + max([fin[x] for x in tasks[n][1]] or [0])
        for m in rev[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    if len(order) != len(tasks): raise ValueError("cycle")
    return order, max(fin.values(), default=0)
""",
"T15/ledger.py": """import csv, json, re, sys, datetime, collections
rates = json.load(open(sys.argv[2], encoding="utf-8"))
months = collections.Counter(); best = None; invalid = 0
with open(sys.argv[1], newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        dt = None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"):
            try: dt = datetime.datetime.strptime(row["date"], fmt).date(); break
            except ValueError: pass
        s = row["amount"].strip(); neg = False
        if s.startswith("(") and s.endswith(")"): neg, s = True, s[1:-1]
        s = s.replace(",", "")
        if dt is None or not re.fullmatch(r"[+-]?[0-9]+(\\.[0-9]+)?", s) or row["currency"] not in rates:
            invalid += 1; continue
        v = float(s) * (-1 if neg else 1) * rates[row["currency"]]
        months[dt.strftime("%Y-%m")] += v
        if v < 0 and (best is None or v < best[0]): best = (v, row["desc"])
print(json.dumps({"months": {k: round(v) for k, v in sorted(months.items())}, "largest_expense": best[1] if best else None, "invalid_rows": invalid}, ensure_ascii=False))
""",
"T16/answers.json": json.dumps(dg.events_answers(dg.gen_events(3))[0], ensure_ascii=False),
"T17/answers.json": json.dumps({"solution": dg.puzzle()["solution"]}, ensure_ascii=False),
"T18/query.sql": dg.REF_SQL2 + ";\n",
})
for k, body in SOL.items():
    t, f = k.split("/")
    d = prepare("reference", "oracle", t, 1, force=True)
    (d / "answer" / f).write_text(body, encoding="utf-8")
print("oracle written:", len(SOL))
