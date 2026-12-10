#!/bin/bash
# usage: wait_idle.sh <rep폴더> [최대초=165] : answer 생성 후 Ollama 로그가 40초 멈추면 종료. 출력: DONE/PENDING
R=$1; MAX=${2:-165}; L=$HOME/.ollama/logs/server.log; t0=$(date +%s)
while [ $(( $(date +%s) - t0 )) -lt $MAX ]; do
  sleep 5
  if [ -n "$(ls $R/answer 2>/dev/null)" ]; then
    age=$(( $(date +%s) - $(stat -f %m $L) ))
    [ $age -ge 40 ] && { echo DONE; ls $R/answer; exit 0; }
  fi
done
echo PENDING; ls $R/answer 2>/dev/null; echo "log_age=$(( $(date +%s) - $(stat -f %m $L) ))s"
