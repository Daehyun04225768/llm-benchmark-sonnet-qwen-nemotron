"""채점 결과 집계 → results.csv, report.md.  사용: python3 aggregate.py"""
from __future__ import annotations
import csv, json, statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = []
for sj in sorted((ROOT / "runs").glob("*/*/T*/rep*/score.json")):
    d = sj.parent
    if d.parts[-4].startswith("smoke") or d.parts[-4] == "reference": continue
    s = json.loads(sj.read_text()); m = json.loads((d / "meta.json").read_text())
    rows.append(dict(env=m["env"], model=m["model"], task=m["task"], category=m["category"], rep=m["rep"],
                     score=s["score"], wall_s=m.get("wall_s"), tokens_in=m.get("tokens_in"), tokens_out=m.get("tokens_out"),
                     decode_tok_s=m.get("decode_tok_s"), harness=m.get("harness", "agent" if m.get("manual") else ""), detail=s["detail"]))
if not rows:
    raise SystemExit("채점 결과 없음 (grade.py 먼저 실행)")
with open(ROOT / "results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def mean(x):
    x = [v for v in x if v is not None]
    return round(st.mean(x), 2) if x else "-"


def table(head, body):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in body])


groups = defaultdict(list)
for r in rows: groups[(r["env"], r["model"])].append(r)
cats = sorted({r["category"] for r in rows}); tasks = sorted({r["task"] for r in rows})

out = ["# 벤치마크 결과\n"]
env = ROOT / "ENVIRONMENT.json"
if env.exists():
    e = json.loads(env.read_text())
    out.append(f"**측정 PC**: {e.get('hardware', {}).get('summary', '')} / macOS {e.get('macos', '')}\n")
out.append("## 1. 종합 (점수 0~1, 시간·토큰은 과제 평균)\n")
body = []
for (en, mo), rs in sorted(groups.items()):
    by_task = defaultdict(list)
    for r in rs: by_task[r["task"]].append(r["score"])
    body.append([en, mo, len(by_task), mean([st.mean(v) for v in by_task.values()]),
                 mean([r["wall_s"] for r in rs]), mean([r["tokens_out"] for r in rs]), mean([r["decode_tok_s"] for r in rs]),
                 mean([st.pstdev(v) for v in by_task.values() if len(v) > 1])])
out.append(table(["환경", "모델", "과제수", "평균점수", "평균시간(s)", "평균출력토큰", "decode tok/s", "반복 표준편차"], body))
out.append("\n## 2. 카테고리별 평균 점수\n")
out.append(table(["환경", "모델"] + cats, [[en, mo] + [mean([r["score"] for r in rs if r["category"] == c]) for c in cats] for (en, mo), rs in sorted(groups.items())]))
out.append("\n## 3. 과제별 평균 점수\n")
out.append(table(["환경", "모델"] + tasks, [[en, mo] + [mean([r["score"] for r in rs if r["task"] == t]) for t in tasks] for (en, mo), rs in sorted(groups.items())]))
out.append("\n> 하네스(에이전트/헤드리스) 차이는 환경 열로 구분한다. 같은 모델을 다른 환경에서 돌린 행끼리 비교하면 하네스 효과를 분리할 수 있다.\n")
(ROOT / "report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
