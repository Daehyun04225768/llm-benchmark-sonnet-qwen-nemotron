"""수동(에이전트) 실행의 시간·토큰 기록.
  python3 mark.py start <rep폴더>
  python3 mark.py end   <rep폴더> [--tin N] [--tout N] [--turns N] [--note 메모]
end 시 경과 시간(wall_s)이 meta.json 에 기록된다. 토큰은 환경 UI에 보이는 값을 직접 입력."""
from __future__ import annotations
import argparse, json, time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["start", "end"]); ap.add_argument("dir")
ap.add_argument("--tin", type=int); ap.add_argument("--tout", type=int)
ap.add_argument("--turns", type=int); ap.add_argument("--note")
a = ap.parse_args()
f = Path(a.dir) / "meta.json"
m = json.loads(f.read_text())
if a.action == "start":
    m["started_at"] = time.time()
else:
    m["wall_s"] = round(time.time() - m["started_at"], 1)
    for k, v in (("tokens_in", a.tin), ("tokens_out", a.tout), ("turns", a.turns), ("note", a.note)):
        if v is not None: m[k] = v
    m["manual"] = True
f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print(m)
