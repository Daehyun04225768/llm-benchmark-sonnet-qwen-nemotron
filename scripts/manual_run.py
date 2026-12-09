"""aerogravity 수동 실험 보조.
  python3 manual_run.py next <env> <model> [--tasks T01,T02]   # 다음 미완료 rep: 경로 출력 + prompt.md 클립보드 복사 + 타이머 시작
  python3 manual_run.py done <env> <model> [--tin N --tout N --turns N --note 메모]  # 진행 중인 rep 종료 + 채점
  python3 manual_run.py status <env> <model>                    # 진행 현황"""
import argparse, json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "runs"
ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["next", "done", "status"]); ap.add_argument("env"); ap.add_argument("model")
ap.add_argument("--tasks"); ap.add_argument("--tin", type=int); ap.add_argument("--tout", type=int)
ap.add_argument("--turns", type=int); ap.add_argument("--note")
a = ap.parse_args()
base = R / a.env / a.model
reps = sorted(base.glob("T*/rep*"))
if a.tasks: reps = [r for r in reps if r.parent.name in a.tasks.split(",")]
meta = lambda r: json.loads((r / "meta.json").read_text())
running = [r for r in reps if "started_at" in meta(r) and "wall_s" not in meta(r)]
pending = [r for r in reps if "started_at" not in meta(r)]
S = Path(__file__).parent
if a.action == "status":
    print(f"완료 {len(reps)-len(running)-len(pending)} / 진행중 {len(running)} / 대기 {len(pending)}  (총 {len(reps)})")
    if running: print("진행중:", running[0])
elif a.action == "next":
    if running: sys.exit(f"이미 진행 중: {running[0]}  (먼저 done)")
    if not pending: sys.exit("대기 없음")
    r = pending[0]
    subprocess.run(["python3", str(S / "mark.py"), "start", str(r)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["pbcopy"], input=(r / "prompt.md").read_bytes())
    print(f"작업 폴더로 여세요: {r}\nprompt.md 가 클립보드에 복사됨 → aerogravity 새 세션에 붙여넣기. 타이머 시작됨.")
else:
    if not running: sys.exit("진행 중인 rep 없음")
    r = running[0]
    cmd = ["python3", str(S / "mark.py"), "end", str(r)]
    for k in ("tin", "tout", "turns", "note"):
        v = getattr(a, k)
        if v is not None: cmd += [f"--{k}", str(v)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["python3", str(S / "grade.py"), str(r.relative_to(R))])
