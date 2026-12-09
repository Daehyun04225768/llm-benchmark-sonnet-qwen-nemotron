"""작업 폴더 준비. 에이전트 환경(Claude Code, aerogravity)용:
  python3 prepare.py <env> <model_label> [--tasks T01,T02] [--reps 3]
-> runs/<env>/<model>/<task>/rep<k>/{prompt.md,input/,answer/,meta.json}  (에이전트는 이 rep 폴더를 작업 폴더로 연다)"""
from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def all_tasks():
    return sorted(p.name for p in (ROOT / "tasks").iterdir() if p.is_dir())


def prepare(env, model, task, rep, force=False):
    d = ROOT / "runs" / env / model / task / f"rep{rep}"
    if d.exists() and force:
        shutil.rmtree(d)
    if d.exists():
        return d
    (d / "answer").mkdir(parents=True)
    src = ROOT / "tasks" / task
    shutil.copy(src / "prompt.md", d / "prompt.md")
    if (src / "input").exists():
        shutil.copytree(src / "input", d / "input")
    meta = {"env": env, "model": model, "task": task, "rep": rep, "category": json.loads((src / "task.json").read_text())["category"]}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("env"); ap.add_argument("model")
    ap.add_argument("--tasks", default="all"); ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    tasks = all_tasks() if a.tasks == "all" else a.tasks.split(",")
    for t in tasks:
        for k in range(1, a.reps + 1):
            print(prepare(a.env, a.model, t, k, a.force))
