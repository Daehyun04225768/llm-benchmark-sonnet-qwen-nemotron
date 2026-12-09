"""aerogravity 한 rep 대기·종료 보조 (Ollama 서버 로그 기준).
  python3 aero_wait.py <rep폴더> [--quiet 60] [--max 1500]
시작 이후 /api/chat 호출이 --quiet 초 동안 없으면 종료로 보고, 마지막 호출 완료 시각으로 wall_s 를 meta.json 에 기록한다(+ 호출 횟수)."""
import argparse, json, re, time, datetime
from pathlib import Path
LOG = Path.home() / ".ollama/logs/server.log"
ap = argparse.ArgumentParser(); ap.add_argument("rep"); ap.add_argument("--quiet", type=int, default=60); ap.add_argument("--max", type=int, default=1500)
a = ap.parse_args(); f = Path(a.rep) / "meta.json"; m = json.loads(f.read_text()); t0 = m["started_at"]
def calls():
    out = []
    for l in LOG.read_text(errors="ignore").splitlines()[-4000:]:
        g = re.match(r"\[GIN\] (\d{4}/\d\d/\d\d - \d\d:\d\d:\d\d) \| 200 \|.*POST\s+\"/api/chat\"", l)
        if g: out.append(datetime.datetime.strptime(g[1], "%Y/%m/%d - %H:%M:%S").timestamp())
    return [t for t in out if t >= t0 - 1]
while True:
    c = calls(); now = time.time()
    if c and now - c[-1] >= a.quiet: break
    if now - t0 > a.max: break
    time.sleep(5)
c = calls()
m["wall_s"] = round((c[-1] if c else time.time()) - t0, 1); m["llm_calls"] = len(c); m["manual"] = True
f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wall_s={m['wall_s']} llm_calls={len(c)} answer_files={[p.name for p in (Path(a.rep)/'answer').glob('*')]}")
