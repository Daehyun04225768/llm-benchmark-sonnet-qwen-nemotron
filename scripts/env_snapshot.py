"""측정 PC·소프트웨어 환경을 ENVIRONMENT.json 에 기록 (실험 직전에 실행)."""
from __future__ import annotations
import json, plistlib, re, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sh(cmd):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e: return f"error: {e}"


def app_ver(app):
    try: return plistlib.loads(Path(f"/Applications/{app}.app/Contents/Info.plist").read_bytes()).get("CFBundleShortVersionString")
    except Exception: return None


hw = sh("system_profiler SPHardwareDataType")
g = lambda k: (re.search(rf"{k}:\s*(.+)", hw) or [None, ""])[1].strip()
info = {
    "captured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "hardware": {"model": g("Model Name"), "chip": g("Chip"), "cores": g("Total Number of Cores"), "memory": g("Memory"),
                 "gpu_cores": (re.search(r"Total Number of Cores:\s*(\d+)", sh("system_profiler SPDisplaysDataType")) or [None, ""])[1],
                 "summary": f"{g('Model Name')} / {g('Chip')} / {g('Memory')} 통합메모리"},
    "macos": sh("sw_vers -productVersion"),
    "python_system": sh("python3 --version"),
    "ollama": {"version": sh("ollama --version"), "models": sh("ollama list"), "env": sh("env | grep ^OLLAMA_ || true")},
    "apps": {a: app_ver(a) for a in ["Aerogravity", "Ollama", "LM Studio", "Claude"]},
    "power": sh("pmset -g batt | head -1"),
    "disk_free": sh("df -h /Volumes/AI_Model_Daehyun | tail -1"),
}
for tag in re.findall(r"^(\S+)", info["ollama"]["models"], re.M)[1:]:
    info["ollama"].setdefault("show", {})[tag] = sh(f"ollama show {tag} | head -20")
(ROOT / "ENVIRONMENT.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(info["hardware"], ensure_ascii=False), info["apps"])
