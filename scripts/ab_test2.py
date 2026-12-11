"""A/B: Aerogravity 호출 조건 재현(Ollama API 직접). 변수: sys(full|none) x repeat_penalty(1.3|1.0). 사용: ab_test.py T05 T08 ..."""
import json, sys, time, shutil, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "runs/aerogravity/qwen38_27b"
SYS = (ROOT / "scripts/data/aero_system_prompt.txt").read_text()
TOOLS = json.loads((ROOT / "scripts/data/aero_tools.json").read_text())
VARIANTS = {"t1-rp10": (True, 1.0, None), "t0-rp10": (True, 1.0, 0.0), "t0.3-rp10": (True, 1.0, 0.3), "sysfull-rp13": (True, 1.3, None), "sysfull-rp10": (True, 1.0, None), "sysnone-rp13": (False, 1.3, None), "sysnone-rp10": (False, 1.0, None)}
def chat(body):
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))
def run(task, var):
    full, rp, temp = VARIANTS[var]
    d = ROOT / f"runs/ab-{var}/qwen38_27b/{task}/rep1"
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True); (d / "answer").mkdir()
    shutil.copy(SRC / task / "rep1/prompt.md", d / "prompt.md")
    if (SRC / task / "rep1/input").exists(): shutil.copytree(SRC / task / "rep1/input", d / "input")
    msgs = ([{"role": "system", "content": SYS}] if full else []) + [{"role": "user", "content": (d / "prompt.md").read_text()}]
    log, t0 = [], time.time()
    def P(p):
        p = Path(p); p = p if p.is_absolute() else d / p
        rp_ = p.resolve()
        if d.resolve() not in [rp_, *rp_.parents]: raise ValueError("rep 폴더 밖 경로")
        return rp_
    for it in range(8):
        try:
          r = chat({"model": "qwen3.8:27b-q4_K_M", "messages": msgs, "tools": TOOLS, "stream": False, "think": False,
                  "options": {"num_ctx": 24576, "repeat_penalty": rp, "num_predict": 8000, **({"temperature": temp, "seed": 42} if temp is not None else {})}})
        except urllib.error.HTTPError as e:
            log.append({"iter": it, "http_error": e.code}); break
        m = r["message"]; calls = m.get("tool_calls") or []
        log.append({"iter": it, "content_head": (m.get("content") or "")[:300], "calls": [c["function"]["name"] for c in calls], "eval": r.get("eval_count")})
        msgs.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": calls} if calls else {})})
        if not calls: break
        for c in calls:
            n, a = c["function"]["name"], c["function"]["arguments"]
            try:
                if n == "read_file": out = P(a["path"]).read_text()[:12000]
                elif n == "list_dir": out = "\n".join(x.name for x in P(a["path"]).iterdir())
                elif n in ("write_file", "append_file"):
                    p = P(a["path"]); p.parent.mkdir(parents=True, exist_ok=True)
                    with open(p, "w" if n == "write_file" else "a") as f: f.write(a["content"])
                    out = f"{n} ok ({len(a['content'])}자)"
                else: out = "이 실험에서 지원하지 않는 도구"
            except Exception as e: out = f"실패: {e}"
            msgs.append({"role": "tool", "tool_name": n, "content": out})
    (d / "meta.json").write_text(json.dumps({"env": f"ab-{var}", "task": task, "wall_s": round(time.time() - t0, 1), "log": log}, ensure_ascii=False, indent=1))
    print(task, var, round(time.time() - t0), "s", [l.get("calls", "HTTP%s" % l.get("http_error")) for l in log], flush=True)
if __name__ == "__main__":
    for t in sys.argv[1:]:
        for v in ("t1-rp10","t0-rp10"):
            if (ROOT / f"runs/ab-{v}/qwen38_27b/{t}/rep1/meta.json").exists(): continue
            run(t, v)
