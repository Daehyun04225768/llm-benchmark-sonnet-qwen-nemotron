#!/bin/bash
# usage: rec_next.sh <TASK> "<note>"   (think-low 환경: 현재 rep 기록·채점 후 다음 rep 열기)
cd "$(dirname "$0")"
E=${AERO_ENV:-aerogravity-think-low}; R=../runs/$E/qwen38_27b/$1/rep1
python3 aero_wait.py $R --quiet 40 --max 150
python3 - "$R/meta.json" "$2" <<'P'
import json,sys,os
f=sys.argv[1]; m=json.load(open(f)); m["note"]=os.environ.get("AERO_TAG","qwenThinking=low, rep폴더내허용. ")+sys.argv[2]
json.dump(m,open(f,"w"),ensure_ascii=False,indent=1)
P
python3 grade.py $E/qwen38_27b/$1 2>&1 | tail -1 | cut -c1-160
./aero_open.sh qwen38_27b $E 2>&1 | head -${3:-30}
