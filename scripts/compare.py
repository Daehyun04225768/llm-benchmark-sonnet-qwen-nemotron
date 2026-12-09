"""직접호출(headless) vs aerogravity 비교표. 출력: ../COMPARE.md"""
import csv, collections, statistics as st
from pathlib import Path
root = Path(__file__).resolve().parent.parent
PAIRS = {"qwen38_27b": ("headless-ollama", "aerogravity"), "nemotron3": ("headless-api", "aerogravity")}
PAIRS2 = {"qwen38_27b@think-low": ("headless-ollama", "aerogravity-think-low")}
PAIRS.update({k.split("@")[0] + "|" + k.split("@")[1]: v for k, v in PAIRS2.items()})
d = collections.defaultdict(lambda: collections.defaultdict(list))
for r in csv.DictReader(open(root / "results.csv")):
    d[(r["env"], r["model"])][r["task"]].append(r)
f = lambda rows, k: [float(x[k]) for x in rows if x[k] not in ("", "-")]
out = ["# 직접호출 vs aerogravity\n"]
for mk, (h, g) in PAIRS.items():
    m = mk.split("|")[0]
    H, G = d.get((h, m), {}), d.get((g, m), {})
    tasks = sorted(set(H) & set(G))
    out.append(f"## {mk}  ({h} ↔ {g}, 공통 과제 {len(tasks)}개)\n")
    if not tasks: out.append("aerogravity 결과 없음\n"); continue
    out.append("| 과제 | 직접 점수 | aero 점수 | Δ | 직접 시간(s) | aero 시간(s) |\n|---|---|---|---|---|---|")
    sh, sg = [], []
    for t in tasks:
        a, b = st.mean(f(H[t], "score")), st.mean(f(G[t], "score")); sh.append(a); sg.append(b)
        ta, tb = f(H[t], "wall_s"), f(G[t], "wall_s")
        out.append(f"| {t} | {a:.2f} | {b:.2f} | {b-a:+.2f} | {st.mean(ta):.0f} | {st.mean(tb):.0f} |" if ta and tb else f"| {t} | {a:.2f} | {b:.2f} | {b-a:+.2f} | - | - |")
    out.append(f"\n**평균 점수** 직접 {st.mean(sh):.3f} → aero {st.mean(sg):.3f} (Δ {st.mean(sg)-st.mean(sh):+.3f})\n")
(root / "COMPARE.md").write_text("\n".join(out), encoding="utf-8"); print("\n".join(out))
