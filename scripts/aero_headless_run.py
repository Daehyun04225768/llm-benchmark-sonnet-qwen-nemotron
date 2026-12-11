"""Aerogravity 헤드리스 실행기 드라이버. 사용:
  python3 aero_headless_run.py --env aerogravity-headless --label qwen38_27b --model qwen3.8:27b-q4_K_M --tasks T05,T12
  (--cfg key=value 반복 가능, 예: --cfg ollama.temperature=0 --cfg ollama.qwenThinking=off)
"""
from __future__ import annotations
import argparse, json, subprocess, time
from pathlib import Path
from prepare import prepare, all_tasks, ROOT

ap = argparse.ArgumentParser()
ap.add_argument("--env", required=True); ap.add_argument("--label", required=True); ap.add_argument("--model", required=True)
ap.add_argument("--order", default="ollama"); ap.add_argument("--tasks", default="all"); ap.add_argument("--reps", type=int, default=1)
ap.add_argument("--cfg", action="append", default=[]); ap.add_argument("--timeout", type=int, default=1200)
ap.add_argument("--out", default=str(ROOT / "patched/aero-headless/out")); ap.add_argument("--force", action="store_true")
a = ap.parse_args()
for t in (all_tasks() if a.tasks == "all" else a.tasks.split(",")):
    for k in range(1, a.reps + 1):
        d = prepare(a.env, a.label, t, k, a.force)
        mf = d / "meta.json"; meta = json.loads(mf.read_text())
        if meta.get("done") and not a.force:
            print("skip", d.relative_to(ROOT)); continue
        cmd = ["node", str(Path(__file__).parent / "aero_headless.cjs"), "--rep", str(d), "--model", a.model, "--order", a.order,
               "--out", a.out, "--timeout", str(a.timeout)]
        for c in a.cfg: cmd += ["--cfg", c]
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        line = (r.stdout.strip().splitlines() or ["{}"])[-1]
        try: res = json.loads(line)
        except Exception: res = {"error": (r.stderr or r.stdout)[-300:]}
        ok = r.returncode == 0 and isinstance(res, dict) and "wall_s" in res and not (res.get("error") and not (d / "headless_trace.json").exists())
        if not ok: res = {**res, "error": res.get("error") or (r.stderr or r.stdout)[-300:] or f"exit {r.returncode}"}
        meta.update(res, harness="aerogravity-headless", model_id=a.model, cfg=a.cfg, order=a.order, done=ok, wall_s=round(time.time() - t0, 1))
        mf.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(d.relative_to(ROOT), {x: res.get(x) for x in ("wall_s", "aborted", "error", "denied")}, flush=True)
