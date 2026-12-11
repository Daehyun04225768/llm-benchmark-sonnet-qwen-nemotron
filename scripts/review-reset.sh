#!/usr/bin/env bash
# USER-ONLY: clears the automatic-retry counter for a ticket. Needs a real terminal and a typed confirmation.
# Not exposed as an npm script and not reachable from codex-review.sh. Every use is logged.
set -euo pipefail
TICKET="${1:-}"
[[ "$TICKET" =~ ^T[0-9]+(\.[0-9]+)?$ ]] || { echo "usage: review-reset.sh Tn" >&2; exit 2; }
if [ ! -t 0 ] || [ ! -t 1 ]; then echo "refused: run this yourself in an interactive terminal (no automation)" >&2; exit 3; fi
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${REVIEW_ROOT:-$(git -C "$HERE/.." rev-parse --show-toplevel)}"
STATE_DIR="$ROOT/.codex-reviews/state"
PREV="$(node "$HERE/review-check.mjs" show "$STATE_DIR" "$TICKET")"
printf 'Ticket %s has fail_count=%s. Type "RESET %s" to confirm user approval: ' "$TICKET" "$PREV" "$TICKET"
read -r ANSWER < /dev/tty
[ "$ANSWER" = "RESET $TICKET" ] || { echo "not confirmed" >&2; exit 4; }
mkdir -p "$STATE_DIR"
printf '{"fail_count":0}\n' > "$STATE_DIR/$TICKET.json"
printf '%s ticket=%s previous_fail_count=%s user=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$TICKET" "$PREV" "$(id -un)" >> "$STATE_DIR/reset.log"
echo "reset done; logged to $STATE_DIR/reset.log"
