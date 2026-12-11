#!/usr/bin/env bash
# USER-ONLY: removes a stale review lock left by a killed run. Needs a real terminal and a typed confirmation.
# Not exposed as an npm script and never called by codex-review.sh. Every use is logged.
set -euo pipefail
if [ ! -t 0 ] || [ ! -t 1 ]; then echo "refused: run this yourself in an interactive terminal (no automation)" >&2; exit 3; fi
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${REVIEW_ROOT:-$(git -C "$HERE/.." rev-parse --show-toplevel)}"
STATE_DIR="$ROOT/.codex-reviews/state"
LOCK="$STATE_DIR/review.lock"
[ -d "$LOCK" ] || { echo "no lock present"; exit 0; }
PID="$(cat "$LOCK/pid" 2>/dev/null || echo unknown)"
if [ "$PID" != unknown ] && kill -0 "$PID" 2>/dev/null; then echo "warning: process $PID is still alive"; fi
printf 'Lock held by pid=%s. Type "UNLOCK" to confirm user approval: ' "$PID"
read -r ANSWER < /dev/tty
[ "$ANSWER" = "UNLOCK" ] || { echo "not confirmed" >&2; exit 4; }
rm -f "$LOCK/pid"; rmdir "$LOCK"
printf '%s unlock pid=%s user=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$PID" "$(id -un)" >> "$STATE_DIR/reset.log"
echo "lock released; logged to $STATE_DIR/reset.log"
