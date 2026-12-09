"""aerogravity 밖(헤드리스) 자동 실행기. 같은 tasks/ 를 API로 호출한다.
backend:
  ollama      로컬 Ollama 네이티브 API (num_ctx/think 제어, 토큰·속도 정확)
  openai      OpenAI 호환 API (LM Studio localhost:1234/v1, OpenRouter, NVIDIA 등)
  claude-cli  `claude -p` (에이전트형, 작업 폴더에서 직접 파일 작성)
예)
  python3 run_headless.py --env headless-ollama --label qwen38_27b --backend ollama --model qwen3.8:27b-q4_K_M --num-ctx 32768
  python3 run_headless.py --env headless-api --label nemotron3 --backend openai --base-url https://openrouter.ai/api/v1 --api-key-env OPENROUTER_API_KEY --model <모델ID>
  python3 run_headless.py --env headless-lmstudio --label qwen38_27b --backend openai --base-url http://localhost:1234/v1 --model <LM Studio 모델ID>
  python3 run_headless.py --env claude-cli --label sonnet55 --backend claude-cli --model claude-sonnet-5-5
"""
from __future__ import annotations
import argparse, json, os, re, subprocess, time, urllib.request
from pathlib import Path
from prepare import prepare, all_tasks, ROOT


HEADLESS_NOTE = """> **환경 안내**: 이 환경에는 코드 실행·파일 쓰기 도구가 없다. 모든 결과 파일은 `### FILE: answer/<파일명>` 한 줄 다음에 코드펜스로 **파일 내용 그대로** 출력하라.
> 값을 답하는 과제(answers.json 등)는 계산을 직접 수행해 최종 값이 담긴 JSON을 출력하고, 계산용 코드를 답으로 내지 말 것.

"""


def build_prompt(d: Path, headless: bool = True) -> str:
    p = (HEADLESS_NOTE if headless else "") + (d / "prompt.md").read_text(encoding="utf-8")
    inp = d / "input"
    if headless and inp.exists():
        p += "\n\n## 입력 파일\n"
        for f in sorted(inp.iterdir()):
            p += f"\n### input/{f.name}\n```\n{f.read_text(encoding='utf-8')}\n```\n"
    return p


def post(url, body, headers, timeout):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def call_ollama(a, prompt):
    body = {"model": a.model, "stream": False, "messages": [{"role": "user", "content": prompt}],
            "options": {"num_ctx": a.num_ctx, "temperature": a.temperature, "seed": a.seed}}
    if a.think:
        body["think"] = False if a.think == "off" else a.think
    t0 = time.time()
    r = post(a.base_url.rstrip("/") + "/api/chat", body, {}, a.timeout)
    ev = r.get("eval_duration", 0) / 1e9
    return r["message"]["content"], {
        "wall_s": round(time.time() - t0, 1), "tokens_in": r.get("prompt_eval_count"), "tokens_out": r.get("eval_count"),
        "decode_tok_s": round(r["eval_count"] / ev, 2) if ev else None,
        "prefill_s": round(r.get("prompt_eval_duration", 0) / 1e9, 2), "load_s": round(r.get("load_duration", 0) / 1e9, 2),
        "thinking_chars": len(r["message"].get("thinking") or "")}


def call_openai(a, prompt):
    h = {"Authorization": "Bearer " + os.environ[a.api_key_env]} if a.api_key_env else {}
    body = {"model": a.model, "messages": [{"role": "user", "content": prompt}], "temperature": a.temperature, "max_tokens": a.max_tokens}
    t0 = time.time()
    r = post(a.base_url.rstrip("/") + "/chat/completions", body, h, a.timeout)
    u = r.get("usage", {})
    w = time.time() - t0
    return r["choices"][0]["message"]["content"] or "", {
        "wall_s": round(w, 1), "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens"),
        "decode_tok_s": round(u["completion_tokens"] / w, 2) if u.get("completion_tokens") else None}


def claude_bin():
    import glob
    if os.environ.get("CLAUDE_BIN"): return os.environ["CLAUDE_BIN"]
    import shutil
    if shutil.which("claude"): return shutil.which("claude")
    c = sorted(glob.glob(os.path.expanduser("~/Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude")))
    if not c: raise RuntimeError("claude 바이너리를 찾지 못함 (CLAUDE_BIN 설정)")
    return c[-1]


def call_claude(a, prompt, d):
    """프로젝트 밖 임시 폴더에서 실행(채점기·정답·다른 런 접근 차단) 후 answer/ 만 회수."""
    import shutil, tempfile
    tmp = Path(tempfile.mkdtemp(prefix="bench_"))
    try:
        (tmp / "answer").mkdir()
        shutil.copy(d / "prompt.md", tmp / "prompt.md")
        if (d / "input").exists(): shutil.copytree(d / "input", tmp / "input")
        cmd = [claude_bin(), "-p", "--model", a.model, "--output-format", "json", "--no-session-persistence",
               "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "project,local",
               "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep"]
        t0 = time.time()
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=tmp, timeout=a.timeout)
        wall = round(time.time() - t0, 1)
        for f in (tmp / "answer").rglob("*"):
            if f.is_file():
                dst = d / "answer" / f.relative_to(tmp / "answer"); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, dst)
        (d / "claude_result.json").write_text(p.stdout, encoding="utf-8")
        try: j = json.loads(p.stdout)
        except Exception: return p.stdout + p.stderr, {"wall_s": wall, "error": "non-json output"}
        u = j.get("usage", {})
        return j.get("result", ""), {"wall_s": wall, "tokens_in": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
                                     "tokens_out": u.get("output_tokens"), "turns": j.get("num_turns"), "cost_usd": j.get("total_cost_usd"),
                                     "is_error": j.get("is_error")}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def extract_files(resp: str, d: Path, expected):
    """응답의 `### FILE: answer/x` + 코드펜스 블록을 answer/ 로 저장. 없으면 코드펜스 1개 + 파일 1개일 때 폴백."""
    n = 0
    for m in re.finditer(r"###\s*FILE:\s*(?:answer/)?(\S+)\s*\n```[^\n]*\n(.*?)\n```", resp, re.S):
        (d / "answer" / Path(m.group(1)).name).write_text(m.group(2) + "\n", encoding="utf-8"); n += 1
    if n == 0 and len(expected) == 1:
        fences = re.findall(r"```[^\n]*\n(.*?)\n```", resp, re.S)
        if len(fences) >= 1:
            (d / "answer" / expected[0]).write_text(fences[-1 if len(fences) == 1 else 0] + "\n", encoding="utf-8"); n = 1
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True); ap.add_argument("--label", required=True)
    ap.add_argument("--backend", required=True, choices=["ollama", "openai", "claude-cli"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="http://localhost:11434")
    ap.add_argument("--api-key-env"); ap.add_argument("--tasks", default="all"); ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--num-ctx", type=int, default=32768); ap.add_argument("--think", help="ollama: off|low|medium|high")
    ap.add_argument("--temperature", type=float, default=0.0); ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-tokens", type=int, default=16384); ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--vary-seed", action="store_true", help="rep마다 seed+rep-1 사용 (temperature>0 일 때 분산 측정)")
    a = ap.parse_args()
    base_seed = a.seed
    for t in (all_tasks() if a.tasks == "all" else a.tasks.split(",")):
        exp = json.loads((ROOT / "tasks" / t / "task.json").read_text())["files"]
        for k in range(1, a.reps + 1):
            d = prepare(a.env, a.label, t, k, a.force)
            mf = d / "meta.json"; meta = json.loads(mf.read_text())
            if meta.get("done") and not a.force:
                print("skip", d.relative_to(ROOT)); continue
            if a.vary_seed: a.seed = base_seed + k - 1
            prompt = build_prompt(d, headless=a.backend != "claude-cli")
            try:
                resp, stats = (call_claude(a, prompt, d) if a.backend == "claude-cli" else
                               call_ollama(a, prompt) if a.backend == "ollama" else call_openai(a, prompt))
            except Exception as e:
                resp, stats = "", {"error": f"{type(e).__name__}: {e}"}
            (d / "response.md").write_text(resp, encoding="utf-8")
            meta.update(stats, backend=a.backend, model_id=a.model, num_ctx=a.num_ctx if a.backend == "ollama" else None,
                        think=a.think, temperature=a.temperature, seed=a.seed, files_extracted=extract_files(resp, d, exp), done=True,
                        harness="agent" if a.backend == "claude-cli" else "headless")
            mf.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
            print(d.relative_to(ROOT), {x: stats.get(x) for x in ("wall_s", "tokens_in", "tokens_out", "decode_tok_s", "error")})
