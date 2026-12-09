#!/bin/bash
# 다음 미완료 rep 시작: 타이머 시작 + 새 창 열기 + 프롬프트 출력
cd "$(dirname "$0")"
M=${1:-qwen38_27b}; E=${2:-aerogravity}
python3 manual_run.py next $E $M >/dev/null || exit 1
R=$(for d in ../runs/$E/$M/T*/rep1; do python3 -c "import json;m=json.load(open('$d/meta.json'));print('$d') if 'started_at' in m and 'wall_s' not in m else None"; done | grep -v None | head -1)
open -a "${AERO_APP:-Aerogravity}" "$R"; sleep 6
echo "$R"; cat "$R/prompt.md"
