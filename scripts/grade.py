"""자동 채점. 사용: python3 grade.py [runs 하위 경로 필터]   (각 rep 폴더에 score.json 기록)"""
from __future__ import annotations
import importlib.util, json, os, random, re, shutil, signal, sqlite3, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import datagen as dg

ROOT = Path(__file__).resolve().parent.parent


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


def timed(sec, fn, *a):
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(sec)
    try:
        return fn(*a)
    finally:
        signal.alarm(0)


def load(path):
    spec = importlib.util.spec_from_file_location("m_" + path.stem, path)
    m = importlib.util.module_from_spec(spec)
    timed(10, spec.loader.exec_module, m)
    return m


def cases(lst):
    ok, fails = 0, []
    for label, fn in lst:
        try:
            if timed(5, fn):
                ok += 1
            else:
                fails.append(label)
        except (Exception, SystemExit) as e:
            fails.append(f"{label}:{type(e).__name__}")
    return ok / len(lst), ("fail: " + ", ".join(fails)) if fails else "all pass"


def run_script(script, arg, timeout=30, *more):
    p = subprocess.run([sys.executable, "-I", str(script), str(arg), *map(str, more)], capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip()[-200:])
    return json.loads(p.stdout)


def missing(ans, name):
    return None if (ans / name).exists() else (0.0, f"missing {name}")


# ---------------- checks ----------------
def t01(ans):
    if (r := missing(ans, "solution.py")): return r
    F = load(ans / "solution.py").merge_intervals

    def ref(iv):
        out = []
        for s, e in sorted(iv):
            if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
            else: out.append([s, e])
        return out

    def norm(x): return [list(p) for p in x]
    rnd = random.Random(5)
    rl = []
    for _ in range(60):
        l = []
        for _ in range(rnd.randint(0, 12)):
            a = rnd.randint(0, 40); l.append([a, a + rnd.randint(0, 8)])
        rl.append(l)

    def mut():
        x = [[3, 4], [1, 2]]; F(x); return x == [[3, 4], [1, 2]]
    return cases([
        ("empty", lambda: norm(F([])) == []),
        ("single", lambda: norm(F([[1, 2]])) == [[1, 2]]),
        ("touch", lambda: norm(F([[1, 2], [2, 3]])) == [[1, 3]]),
        ("unsorted", lambda: norm(F([[8, 10], [1, 3], [2, 6]])) == [[1, 6], [8, 10]]),
        ("nested", lambda: norm(F([[1, 10], [2, 3], [4, 5]])) == [[1, 10]]),
        ("gap", lambda: norm(F([[1, 2], [4, 5]])) == [[1, 2], [4, 5]]),
        ("random60", lambda: all(norm(F([p[:] for p in l])) == ref([p[:] for p in l]) for l in rl)),
        ("no-mutation", mut),
    ])


def t02(ans):
    if (r := missing(ans, "fixed.py")): return r
    m = load(ans / "fixed.py")
    ma, tk, ib = m.moving_average, m.top_k_words, m.is_balanced
    return cases([
        ("ma-basic", lambda: ma([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]),
        ("ma-short", lambda: ma([1, 2], 3) == []),
        ("ma-equal", lambda: ma([1, 2, 3], 3) == [2.0]),
        ("tk-case", lambda: [tuple(x) for x in tk("The the THE a b b", 2)] == [("the", 3), ("b", 2)]),
        ("tk-tie", lambda: [tuple(x) for x in tk("b a c a b c", 2)] == [("a", 2), ("b", 2)]),
        ("tk-empty", lambda: tk("", 3) == []),
        ("ib-ok", lambda: ib("{[()]}") is True and ib("") is True),
        ("ib-close-first", lambda: ib(")") is False),
        ("ib-leftover", lambda: ib("((") is False),
        ("ib-mismatch", lambda: ib("(]") is False),
    ])


def t03(ans):
    if (r := missing(ans, "lru.py")): return r
    L = load(ans / "lru.py").LRUCache

    def c1():
        c = L(2); c.put(1, 1); c.put(2, 2); a = c.get(1) == 1; c.put(3, 3)
        return a and c.get(2) == -1 and c.get(3) == 3 and c.get(1) == 1

    def c2():
        c = L(1); c.put(1, 1); c.put(2, 2); return c.get(1) == -1 and c.get(2) == 2

    def c3():
        c = L(2); c.put(1, 1); c.put(2, 2); c.put(1, 10); c.put(3, 3)
        return c.get(1) == 10 and c.get(2) == -1

    def c4():
        c = L(2); [c.put(i, i) for i in (1, 2, 3)]; return len(c) == 2

    def c5():
        c = L(3); return c.get("x") == -1 and len(c) == 0

    def c6():
        c = L(1000)
        for i in range(200000): c.put(i % 1500, i); c.get((i * 7) % 1500)
        return len(c) == 1000
    return cases([("evict", c1), ("cap1", c2), ("update", c3), ("len", c4), ("missing", c5), ("perf", c6)])


def t04(ans):
    if (r := missing(ans, "report.py")): return r
    with tempfile.TemporaryDirectory() as d:
        text = dg.gen_sales(99, 400); p = Path(d) / "s.csv"; p.write_text(text)
        try: got = run_script(ans / "report.py", p)
        except Exception as e: return 0.0, f"run error: {e}"
    exp = dg.expected_sales(text)
    ok = [k for k in exp if got.get(k) == exp[k]]
    return len(ok) / len(exp), f"ok keys: {ok}"


def t05(ans):
    if (r := missing(ans, "organize.py")): return r
    files = {"a/Report Final.PDF": "1", "b/report final.pdf": "2", "c/report_final.pdf": "3", "x/README": "4",
             "x/Photo 1.JPG": "5", "Photo 1.jpg": "6", "d/e/Notes.TXT": "7", "d/notes.txt": "8", "z/Makefile": "9"}
    exp, groups = {}, {}
    for rel in sorted(files):
        name = os.path.basename(rel).lower().replace(" ", "_")
        stem, ext = os.path.splitext(name)
        groups.setdefault((ext[1:] or "noext", name), []).append(rel)
    for (folder, name), rels in groups.items():
        stem, ext = os.path.splitext(name)
        for k, rel in enumerate(rels):
            exp[f"{folder}/{name if k == 0 else f'{stem}_{k}{ext}'}"] = files[rel]
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "src", Path(d) / "dst"
        for rel, c in files.items():
            (src / rel).parent.mkdir(parents=True, exist_ok=True); (src / rel).write_text(c)
        try:
            m = load(ans / "organize.py"); timed(10, m.organize, str(src), str(dst))
        except Exception as e:
            return 0.0, f"error: {type(e).__name__}: {e}"
        got = {str(p.relative_to(dst)): p.read_text() for p in dst.rglob("*") if p.is_file()} if dst.exists() else {}
        intact = {str(p.relative_to(src)): p.read_text() for p in src.rglob("*") if p.is_file()} == files
    s = 0.6 * (set(got) == set(exp)) + 0.3 * (got == exp) + 0.1 * intact
    return s, f"names_ok={set(got)==set(exp)} content_ok={got==exp} src_intact={intact}"


def jload(ans, name):
    return json.loads((ans / name).read_text(encoding="utf-8"))


def t06(ans):
    if (r := missing(ans, "answers.json")): return r
    try: a = jload(ans, "answers.json")
    except Exception as e: return 0.0, f"bad json: {e}"
    exp = {"q1": sum(i for i in range(1, 101) if i % 3 == 0 or i % 5 == 0), "q2": 50, "q3": pow(2, 100, 7), "q4": 70, "q5": 130, "q6": 832040, "q7": 24}

    def eq(k):
        try: return int(float(a[k])) == exp[k]
        except Exception: return False
    ok = [k for k in exp if eq(k)]
    return len(ok) / 7, f"correct: {ok}"


def t07(ans):
    if (r := missing(ans, "answers.json")): return r
    try: a = jload(ans, "answers.json")
    except Exception as e: return 0.0, f"bad json: {e}"
    _, exp = dg.gen_longdoc(1)
    ok = [k for k in exp if str(a.get(k)).strip() == str(exp[k])]
    return len(ok) / 5, f"correct: {ok}"


def t08(ans):
    if (r := missing(ans, "out.json")): return r
    try: o = jload(ans, "out.json")
    except Exception as e: return 0.0, f"bad json: {e}"
    P = o.get("points") if isinstance(o, dict) else None
    S = o.get("summary") if isinstance(o, dict) else None
    texts = json.dumps(o, ensure_ascii=False)
    return cases([
        ("keys", lambda: isinstance(o, dict) and set(o) == {"title", "points", "summary"}),
        ("title", lambda: isinstance(o["title"], str) and 0 < len(o["title"]) <= 15),
        ("points5", lambda: isinstance(P, list) and len(P) == 5 and all(isinstance(x, str) for x in P)),
        ("points-len", lambda: all(20 <= len(x) <= 40 for x in P)),
        ("points-first", lambda: len({x.strip()[0] for x in P}) == 5),
        ("summary2", lambda: isinstance(S, str) and len(re.findall(r"[.!?](?!\d)", S)) == 2 and S.strip()[-1] in ".!?"),
        ("no-word", lambda: "그리고" not in texts),
    ])


def t09(ans):
    if (r := missing(ans, "summary.md")): return r
    s = (ans / "summary.md").read_text(encoding="utf-8")
    src = (ROOT / "tasks/T09/input/lecture.md").read_text(encoding="utf-8")
    secs = re.split(r"(?m)^## .*$", s)[1:]
    flat = re.sub(r"\s", "", s)
    nospace_h = "".join(l for l in s.splitlines() if not l.startswith("#"))
    allowed = set(re.findall(r"\d+", src))
    return cases([
        ("3-headings", lambda: len(re.findall(r"(?m)^## ", s)) == 3),
        ("sentences", lambda: len(secs) == 3 and all(2 <= len(re.findall(r"\.(?!\d)", sec)) <= 3 for sec in secs)),
        ("length", lambda: 300 <= len(flat) <= 500),
        ("terms", lambda: all(t in flat for t in ["경사하강법", "학습률", "손실함수", "기울기", "에폭"])),
        ("no-new-numbers", lambda: set(re.findall(r"\d+", nospace_h)) <= allowed),
    ])


def t10(ans):
    if (r := missing(ans, "parse_log.py")): return r
    with tempfile.TemporaryDirectory() as d:
        text = dg.gen_log(77, 600); p = Path(d) / "a.log"; p.write_text(text)
        try: got = run_script(ans / "parse_log.py", p)
        except Exception as e: return 0.0, f"run error: {e}"
    exp = dg.expected_log(text)

    def same(k):
        if k == "error_rate_pct":
            try: return abs(float(got[k]) - exp[k]) < 0.011
            except Exception: return False
        return got.get(k) == exp[k]
    ok = [k for k in exp if same(k)]
    return len(ok) / len(exp), f"ok keys: {ok}"


def t11(ans):
    if (r := missing(ans, "query.sql")): return r
    q = (ans / "query.sql").read_text(encoding="utf-8").strip().rstrip(";")
    if not re.match(r"(?is)^\s*(with|select)\b", q): return 0.0, "not a SELECT"
    c = dg.gen_db(7)
    exp = c.execute(dg.REF_SQL).fetchall()
    try:
        c.execute("PRAGMA query_only=ON")
        cur = c.execute(q); got = cur.fetchall(); cols = [x[0] for x in cur.description]
    except Exception as e:
        return 0.0, f"sql error: {e}"
    s = 0.2 * (cols == ["city", "total_amount", "order_count"]) + 0.8 * (got == exp)
    return s, f"cols={cols} rows_match={got == exp}"


def forbidden_calls(src):
    """주석·문자열은 무시하고 AST 에서 eval/exec/compile(내장) 호출과 literal_eval 참조만 탐지. 구문 오류면 정규식 대체."""
    import ast
    try: tree = ast.parse(src)
    except SyntaxError:
        return bool(re.search(r"(?<![\w.])(eval|exec|compile)\s*\(|\bliteral_eval\b", src))
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("eval", "exec", "compile"): return True
        if isinstance(n, ast.Attribute) and n.attr == "literal_eval": return True
        if isinstance(n, ast.Name) and n.id == "literal_eval": return True
    return False


def t12(ans):
    if (r := missing(ans, "calc.py")): return r
    src = (ans / "calc.py").read_text(encoding="utf-8")
    if forbidden_calls(src): return 0.0, "forbidden eval/exec"
    E = load(ans / "calc.py").evaluate

    def raises(x, exc):
        try: E(x)
        except exc: return True
        except Exception: return False
        return False
    ap = lambda a, b: abs(a - b) < 1e-9 * max(1, abs(b))
    rnd = random.Random(12)

    def rexpr(d=0):
        if d > 2 or rnd.random() < 0.3: return str(rnd.choice([1, 2, 3, 4, 5, 7, 2.5, 0.5]))
        k = rnd.random()
        if k < 0.15: return "-" + rexpr(d + 1)
        if k < 0.3: return "(" + rexpr(d + 1) + ")"
        op = rnd.choice(["+", "-", "*", "/", "**", "+", "-", "*"])
        r = rexpr(d + 1)
        if op == "**": r = rnd.choice(["2", "3", "-1", "0.5", "(1+1)"])
        return f"{rexpr(d + 1)} {op} {r}"

    def randoms():
        n = 0
        for _ in range(400):
            e = rexpr()
            try: exp = eval(e)
            except Exception: continue
            if isinstance(exp, complex) or abs(exp) > 1e12: continue
            if not ap(E(e), exp): return False
            n += 1
            if n >= 80: break
        return n >= 40
    V = [(" 3 + 4 * ( 2 - 1 ) ", 7), ("1+2*3", 7), ("(1+2)*3", 9), ("2**3**2", 512), ("-2**2", -4), ("2**-1", 0.5),
         ("10-3-2", 5), ("8/2/2", 2), ("-(3+4)", -7), ("--3", 3), ("2*-3", -6), ("1.5*2", 3), ("+4", 4), ("(-2)**2", 4), ("2*3**2", 18), ("-3**2+10", 1)]
    L = [("vals", lambda: all(ap(E(e), v) for e, v in V)), ("zero-div", lambda: raises("1/0", ZeroDivisionError) and raises("5/(2-2)", ZeroDivisionError))]
    for bad in ["", "   ", "1+", "(1", "1)", "1 2", "abc", "()", "3.14.15", "*3", "2**", "1+*2"]:
        pass
    L.append(("syntax", lambda: all(raises(b, ValueError) for b in ["", "   ", "1+", "(1", "1)", "1 2", "abc", "()", "3.14.15", "*3", "2**", "1+*2", "2 $ 3"])))
    L.append(("random80", randoms))
    return cases(L)


def _fj(words, width):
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


def t13(ans):
    if (r := missing(ans, "justify.py")): return r
    F = load(ans / "justify.py").full_justify
    rnd = random.Random(13)

    def rw(n, w): return ["".join(rnd.choice("abcdefg") for _ in range(rnd.randint(1, w))) for _ in range(n)]
    ex = ["This", "is", "an", "example", "of", "text", "justification."]
    big = [(rw(rnd.randint(1, 25), w), w) for w in [5, 8, 12, 16, 20] for _ in range(8)]
    return cases([
        ("example16", lambda: F(ex, 16) == ["This    is    an", "example  of text", "justification.  "]),
        ("single-word", lambda: F(["hello"], 8) == ["hello   "]),
        ("last-line", lambda: F(["a", "b", "c"], 5) == ["a b c"]),
        ("one-word-lines", lambda: F(["abcde", "fghij"], 5) == ["abcde", "fghij"]),
        ("extra-left", lambda: F(["a", "b", "c", "dd"], 7) == ["a  b  c", "dd     "]),
        ("random40", lambda: all(F(list(w), n) == _fj(w, n) for w, n in big)),
    ])


def _plan(tasks):
    import heapq
    for n, (d, deps) in tasks.items():
        for x in deps:
            if x not in tasks: raise ValueError("unknown")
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


def t14(ans):
    if (r := missing(ans, "planner.py")): return r
    P = load(ans / "planner.py").plan
    rnd = random.Random(14)
    dags = []
    for _ in range(40):
        n = rnd.randint(1, 12); names = [f"t{rnd.randint(0, 99):02d}" for _ in range(n)]; names = sorted(set(names)); rnd.shuffle(names)
        d = {}
        for i, nm in enumerate(names):
            d[nm] = (rnd.randint(1, 9), rnd.sample(names[:i], rnd.randint(0, min(i, 3))))
        dags.append(d)

    def raises(t):
        try: P(t)
        except ValueError: return True
        except Exception: return False
        return False

    def same(d):
        o, t = P(d); eo, et = _plan(d); return list(o) == eo and t == et
    return cases([
        ("empty", lambda: (lambda r: list(r[0]) == [] and r[1] == 0)(P({}))),
        ("chain", lambda: (lambda r: list(r[0]) == ["a", "b", "c"] and r[1] == 6)(P({"c": (3, ["b"]), "b": (2, ["a"]), "a": (1, [])}))),
        ("lexi", lambda: list(P({"b": (1, []), "a": (1, []), "c": (1, ["a", "b"])})[0]) == ["a", "b", "c"]),
        ("parallel", lambda: P({"a": (5, []), "b": (3, []), "c": (1, ["a", "b"])})[1] == 6),
        ("cycle", lambda: raises({"a": (1, ["b"]), "b": (1, ["a"])})),
        ("self-cycle", lambda: raises({"a": (1, ["a"])})),
        ("unknown-dep", lambda: raises({"a": (1, ["zz"])})),
        ("random40", lambda: all(same(d) for d in dags)),
    ])


def t15(ans):
    if (r := missing(ans, "ledger.py")): return r
    with tempfile.TemporaryDirectory() as d:
        text = dg.gen_ledger(15, 300); p = Path(d) / "l.csv"; p.write_bytes(text.encode("utf-8"))
        rp = Path(d) / "r.json"; rp.write_text(json.dumps(dg.RATES))
        try: got = run_script(ans / "ledger.py", p, 30, rp)
        except Exception as e: return 0.0, f"run error: {e}"
    exp = dg.expected_ledger(text, dg.RATES)

    def months_ok():
        g = got.get("months", {}) if isinstance(got, dict) else {}
        return isinstance(g, dict) and set(g) == set(exp["months"]) and all(isinstance(g[k], int) and not isinstance(g[k], bool) and g[k] == exp["months"][k] for k in g)
    if not isinstance(got, dict): return 0.0, "output is not a JSON object"
    def safe(f):
        try: return bool(f())
        except Exception: return False
    res = {"months": safe(months_ok), "largest_expense": safe(lambda: got.get("largest_expense") == exp["largest_expense"]), "invalid_rows": safe(lambda: got.get("invalid_rows") == exp["invalid_rows"])}
    return sum(res.values()) / 3, f"{res}"


def t16(ans):
    if (r := missing(ans, "answers.json")): return r
    try: a = jload(ans, "answers.json")
    except Exception as e: return 0.0, f"bad json: {e}"
    exp, _ = dg.events_answers(dg.gen_events(3))
    if not isinstance(a, dict): return 0.0, "answers.json is not an object"
    def same(k):
        v, e = a.get(k), exp[k]
        if isinstance(e, int): return isinstance(v, int) and not isinstance(v, bool) and v == e
        return isinstance(v, str) and v.strip() == str(e)
    ok = [k for k in exp if same(k)]
    return len(ok) / 5, f"correct: {ok}"


def t17(ans):
    if (r := missing(ans, "answers.json")): return r
    try: sol = jload(ans, "answers.json")["solution"]
    except Exception as e: return 0.0, f"bad json: {e}"
    exp = dg.puzzle()["solution"]; n = 0
    if not isinstance(sol, list) or len(sol) != 4: return 0.0, "solution must be a list of exactly 4 houses"
    for i in range(4):
        for k in dg.ATTR:
            try: n += (set(sol[i]) == set(dg.ATTR)) and sol[i][k] == exp[i][k]
            except Exception: pass
    return n / 16, f"{n}/16 cells"


def t18(ans):
    if (r := missing(ans, "query.sql")): return r
    q = (ans / "query.sql").read_text(encoding="utf-8")
    q = re.sub(r"(?s)/\*.*?\*/", " ", q); q = re.sub(r"(?m)--[^\n]*", " ", q); q = q.strip().rstrip(";").strip()
    if not re.match(r"(?is)^\s*(with|select)\b", q): return 0.0, "not a SELECT"
    c = dg.gen_db(11); exp = c.execute(dg.REF_SQL2).fetchall()
    try:
        import time; t0 = time.time()
        c.set_progress_handler(lambda: 1 if time.time() - t0 > 20 else 0, 10000)
        c.execute("PRAGMA query_only=ON"); cur = c.execute(q); got = cur.fetchmany(50); cols = [x[0] for x in cur.description]
    except Exception as e: return 0.0, f"sql error: {e}"
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    same = len(got) == len(exp) and all(len(g) == 3 and g[0] == e[0] and num(g[1]) and abs(g[1] - e[1]) < 1e-6 and g[2] == e[2] for g, e in zip(got, exp))
    return 0.2 * (cols == ["customer_id", "avg_gap_days", "paid_orders"]) + 0.8 * same, f"cols={cols} rows_match={same}"


CHECKS = {f"T{i:02d}": f for i, f in zip(range(1, 19), [t01, t02, t03, t04, t05, t06, t07, t08, t09, t10, t11, t12, t13, t14, t15, t16, t17, t18])}


def grade_dir(rep: Path):
    task = rep.parent.name
    try:
        score, detail = CHECKS[task](rep / "answer")
    except Exception as e:
        score, detail = 0.0, f"grader error: {type(e).__name__}: {e}"
    (rep / "score.json").write_text(json.dumps({"score": round(score, 4), "detail": detail}, ensure_ascii=False, indent=1), encoding="utf-8")
    return score, detail


if __name__ == "__main__":
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    for rep in sorted((ROOT / "runs").glob("*/*/T*/rep*")):
        if flt in str(rep.relative_to(ROOT / "runs")):
            if rep.parts[-4].startswith("aerogravity"):  # 수동 환경: 실행 완료(wall_s 기록)된 rep 만 채점
                m = json.loads((rep / "meta.json").read_text(encoding="utf-8"))
                if "wall_s" not in m: continue
            s, d = grade_dir(rep)
            print(f"{rep.relative_to(ROOT / 'runs')}: {s:.2f}  {d}")
