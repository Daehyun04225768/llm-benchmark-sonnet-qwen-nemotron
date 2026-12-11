#!/usr/bin/env bash
# Codex read-only verification harness (portable copy from the codex-review-bridge skill).
# See docs/verification/review-policy.md. Same behaviour in every project; project-specific parts are options/env only.
# Every pre-Codex step fails fast (set -e); Codex itself is never run on incomplete input.
set -euo pipefail

usage() {
  echo "usage: codex-review.sh --ticket Tn --base SHA|EMPTY --head SHA --criteria-file docs/verification/criteria/<Tn>.md --criteria-commit SHA [--tests-file F] [--unverified-file F] [--spec-file docs/spec.md] [--spec-sections \"6.3 13\"]" >&2
  echo "       codex-review.sh --ticket M-name --base SHA --head SHA --manual-criteria-text TEXT   (manual, NOT a gate: no state, no verdict record)" >&2
  exit 2
}
die() { echo "ERROR: $*" >&2; exit 2; }

# One global lock serializes every gate run. Acquisition is a single atomic mkdir. If the lock exists the run stops at once
# (exit 11, BLOCKED-like) and never waits, deletes or reclaims it. A process removes ONLY a lock it created itself, on its own exit.
# A lock left behind by a killed process is released only by the user-only script scripts/review-unlock.sh.
LOCK_HELD=0; LOCK=""; TMP_CRIT=""
cleanup() {
  if [ -n "$TMP_CRIT" ]; then rm -f "$TMP_CRIT"; fi
  if [ "$LOCK_HELD" = 1 ]; then rm -f "$LOCK/pid"; rmdir "$LOCK" 2>/dev/null || true; fi
  return 0
}
trap cleanup EXIT
acquire_lock() {
  mkdir -p "$STATE_DIR" || die "cannot create state directory"
  LOCK="$STATE_DIR/review.lock"
  if ! mkdir "$LOCK" 2>/dev/null; then
    LOCK=""
    echo "BLOCKED: review lock exists ($STATE_DIR/review.lock); another review is running or a previous run died. Not run. Release is user-only: scripts/review-unlock.sh" >&2
    exit 11
  fi
  LOCK_HELD=1
  echo "$$" > "$LOCK/pid"
}

TICKET=""; BASE=""; HEAD_SHA=""; CRIT_FILE=""; CRIT_COMMIT=""; MANUAL_TEXT=""; TESTS_FILE=""; UNVERIFIED_FILE=""; V4_SECTIONS=""; SPEC_FILE="${REVIEW_SPEC_FILE:-}"
while [ $# -gt 0 ]; do
  case "$1" in
    --ticket) TICKET="${2:-}"; shift 2;;
    --base) BASE="${2:-}"; shift 2;;
    --head) HEAD_SHA="${2:-}"; shift 2;;
    --criteria-file) CRIT_FILE="${2:-}"; shift 2;;
    --criteria-commit) CRIT_COMMIT="${2:-}"; shift 2;;
    --manual-criteria-text) MANUAL_TEXT="${2:-}"; shift 2;;
    --tests-file) TESTS_FILE="${2:-}"; shift 2;;
    --unverified-file) UNVERIFIED_FILE="${2:-}"; shift 2;;
    --spec-sections|--v4-sections) V4_SECTIONS="${2:-}"; shift 2;;
    --spec-file) SPEC_FILE="${2:-}"; shift 2;;
    *) usage;;
  esac
done
[ -n "$TICKET" ] && [ -n "$BASE" ] && [ -n "$HEAD_SHA" ] || usage
if { [ -n "$CRIT_FILE" ] || [ -n "$CRIT_COMMIT" ]; } && [ -n "$MANUAL_TEXT" ]; then die "use either --criteria-file/--criteria-commit or --manual-criteria-text, not both"; fi
if [ -z "$MANUAL_TEXT" ] && { [ -z "$CRIT_FILE" ] || [ -z "$CRIT_COMMIT" ]; }; then usage; fi

MANUAL=0
if [ -n "$MANUAL_TEXT" ]; then
  MANUAL=1
  [[ "$TICKET" =~ ^M-[A-Za-z0-9._-]+$ ]] || die "manual mode needs a ticket id like M-name"
else
  [[ "$TICKET" =~ ^T[0-9]+(\.[0-9]+)?$ ]] || die "invalid ticket id (expected Tn or Tn.m)"
fi

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${REVIEW_ROOT:-}"
if [ -z "$ROOT" ]; then ROOT="$(git -C "$HERE/.." rev-parse --show-toplevel)"; fi
ROOT_REAL="$(node -e 'process.stdout.write(require("fs").realpathSync(process.argv[1]))' "$ROOT")"
CHECK="$HERE/review-check.mjs"
SCHEMA="${REVIEW_SCHEMA:-$HERE/../docs/verification/review-schema.json}"
find_codex() { # CODEX_BIN env > PATH > well-known install locations
  local c
  if [ -n "${CODEX_BIN:-}" ]; then printf '%s\n' "$CODEX_BIN"; return 0; fi
  if c="$(command -v codex 2>/dev/null)" && [ -x "$c" ]; then printf '%s\n' "$c"; return 0; fi
  for c in "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex" "/Applications/Codex.app/Contents/Resources/codex-cli/bin/codex" \
           "$HOME/.local/bin/codex" "/opt/homebrew/bin/codex" "/usr/local/bin/codex" "$HOME/.npm-global/bin/codex"; do
    if [ -x "$c" ]; then printf '%s\n' "$c"; return 0; fi
  done
  return 1
}
CODEX_BIN="$(find_codex)" || die "codex CLI not found. Install it and/or set CODEX_BIN (run the skill's doctor.py)"
sha256() { if command -v shasum >/dev/null 2>&1; then shasum -a 256; else sha256sum; fi; }
STATE_DIR="$ROOT/.codex-reviews/state"
VERDICT_DIR="${REVIEW_VERDICT_DIR:-$ROOT/docs/verification/verdicts}"

[ -f "$SCHEMA" ] || die "schema file missing: $SCHEMA"
node "$CHECK" schema-check "$SCHEMA" || die "review schema is invalid; Codex was not run"
[ -x "$CODEX_BIN" ] || die "codex binary not executable: $CODEX_BIN"

ROOT_MODE=0
if [ "$BASE" = "EMPTY" ]; then
  ROOT_MODE=1 # root commit: no parent to diff against
  BASE_SHA="EMPTY"
else
  BASE_SHA="$(git -C "$ROOT" rev-parse --verify --quiet "$BASE^{commit}")" || die "unknown base commit: $BASE"
fi
HEAD_SHA="$(git -C "$ROOT" rev-parse --verify --quiet "$HEAD_SHA^{commit}")" || die "unknown head commit"

# ---- criteria: read from an explicit COMMIT, never from the working tree (gate mode) ----
TMP_CRIT="$(mktemp)"
CRIT_BLOB=""; CRIT_COMMIT_SHA=""; CRIT_IDS=""
if [ "$MANUAL" = 1 ]; then
  CRIT_TEXT="$MANUAL_TEXT"
else
  [ "$CRIT_FILE" = "docs/verification/criteria/$TICKET.md" ] || die "criteria path must be exactly docs/verification/criteria/$TICKET.md (repo-relative)"
  CRIT_COMMIT_SHA="$(git -C "$ROOT" rev-parse --verify --quiet "$CRIT_COMMIT^{commit}")" || die "unknown criteria commit: $CRIT_COMMIT"
  git -C "$ROOT" merge-base --is-ancestor "$CRIT_COMMIT_SHA" HEAD || die "criteria commit is not in the current history (uncommitted or foreign criteria are not allowed)"
  LS="$(git -C "$ROOT" ls-tree "$CRIT_COMMIT_SHA" -- "$CRIT_FILE")"
  [ -n "$LS" ] || die "criteria file is not in commit $CRIT_COMMIT_SHA"
  CRIT_MODE="${LS%% *}"
  if [ "$CRIT_MODE" != "100644" ] && [ "$CRIT_MODE" != "100755" ]; then die "criteria file must be a regular file in the commit (symlinks rejected)"; fi
  CRIT_BLOB="$(git -C "$ROOT" rev-parse --verify "$CRIT_COMMIT_SHA:$CRIT_FILE")" || die "cannot resolve criteria blob"
  git -C "$ROOT" cat-file blob "$CRIT_BLOB" > "$TMP_CRIT" || die "cannot read criteria blob"
  [ -s "$TMP_CRIT" ] || die "criteria file is empty"
  CRIT_IDS="$(node "$CHECK" criteria-check "$TICKET" "$TMP_CRIT")" || { echo "ERROR: $CRIT_IDS" >&2; exit 2; }
  CRIT_TEXT="$(cat "$TMP_CRIT")"
fi

for f in "$TESTS_FILE" "$UNVERIFIED_FILE"; do
  if [ -n "$f" ] && [ ! -f "$f" ]; then die "input file not found: $f"; fi
done

writable_dir() { # create the directory and prove we can write into it
  local d="$1" t
  mkdir -p "$d" || return 1
  t="$(mktemp "$d/.w.XXXXXX")" || return 1
  rm -f "$t"
}
if [ "$MANUAL" = 0 ]; then
  acquire_lock
  node "$CHECK" gate "$STATE_DIR" "$TICKET"
  writable_dir "$STATE_DIR" || die "state directory is not writable; Codex was not run"
  writable_dir "$VERDICT_DIR" || die "verdict directory is not writable: $VERDICT_DIR; Codex was not run"
fi

RUN_DIR="$ROOT/.codex-reviews/$TICKET/$(date -u +%Y%m%dT%H%M%SZ)"
writable_dir "$RUN_DIR" || die "cannot create a writable run directory"
if [ "$MANUAL" = 0 ]; then cp "$TMP_CRIT" "$RUN_DIR/criteria.at-commit.md"; fi

# ---- spec sections come from the target SHA, never from the working tree ----
extract_section() {
  awk -v n="$1" 'BEGIN { p = n; gsub(/\./, "\\.", p); re = "^#+ " p "([ .]|$)" }
    /^#+ / { match($0, /^#+/); lvl = RLENGTH; if (on && lvl <= sl) exit; if (!on && $0 ~ re) { on = 1; sl = lvl } }
    on { print; if (++c > 200) exit }' "$2"
}
V4_TEXT=""
if [ -n "$V4_SECTIONS" ]; then
  [ -n "$SPEC_FILE" ] || die "--spec-sections needs --spec-file (or REVIEW_SPEC_FILE)"
  case "$SPEC_FILE" in /*|*..*) die "spec file must be a repo-relative path without .." ;; esac
  git -C "$ROOT" show "$HEAD_SHA:$SPEC_FILE" > "$RUN_DIR/v4.at-head.md" 2>/dev/null || die "$SPEC_FILE not found at $HEAD_SHA"
  for s in $V4_SECTIONS; do
    sec="$(extract_section "$s" "$RUN_DIR/v4.at-head.md")"
    [ -n "$sec" ] || die "spec section $s not found in $SPEC_FILE at $HEAD_SHA"
    V4_TEXT="${V4_TEXT}### spec ${s}"$'\n'"${sec}"$'\n\n'
  done
fi

if [ "$ROOT_MODE" = 1 ]; then
  CHANGED="$(git -C "$ROOT" diff-tree --root --no-commit-id --name-status -r "$HEAD_SHA")"
  DIFF_HINT="git show --root --stat $HEAD_SHA, git show $HEAD_SHA (root commit)"
else
  CHANGED="$(git -C "$ROOT" diff --name-status "$BASE_SHA" "$HEAD_SHA")"
  DIFF_HINT="git diff $BASE_SHA $HEAD_SHA"
fi
[ -n "$CHANGED" ] || die "no changes between the given SHAs"
TESTS_TEXT="not provided"; if [ -n "$TESTS_FILE" ]; then TESTS_TEXT="$(cat "$TESTS_FILE")"; fi
UNVER_TEXT="not provided"; if [ -n "$UNVERIFIED_FILE" ]; then UNVER_TEXT="$(cat "$UNVERIFIED_FILE")"; fi

cat > "$RUN_DIR/prompt.md" <<PROMPT
# 검증 요청: $TICKET

당신은 읽기 전용 검증자다. AGENTS.md 규칙을 따른다. 아래 티켓이 만든 변경만 검증하고 저장소 전체를 재설계하지 않는다.
변경 확인(읽기 전용 명령만 사용): $DIFF_HINT
작업 트리는 대상 SHA와 다를 수 있다. 파일 내용은 git show $HEAD_SHA:<경로>로 읽는다.
결과는 지정된 JSON Schema 형식으로만 답하고 ticket_id는 정확히 "$TICKET"로 쓴다.

판정 규칙:
- requirements_checked에는 완료 조건 ID마다 항목을 정확히 하나씩 넣는다. criterion_id는 기준 파일의 ID(예: $TICKET-C1)를 그대로 쓴다. ID를 빼거나 중복하거나 새로 만들지 않는다. status는 met | not_met | not_verified 중 하나다.
- PASS와 PASS_WITH_FOLLOWUPS는 requirements_checked가 1개 이상이고 모두 met일 때만 쓴다. not_met 또는 not_verified가 하나라도 있으면 쓰지 않는다.
- 외부 키·계정·사용자 결정 같은 외부 조건 때문에 확인하지 못했으면 BLOCKED.
- 구현이나 증빙이 부족해 확인하지 못했으면 FAIL.
- PASS는 findings 0개. PASS_WITH_FOLLOWUPS는 P2·P3만. P0·P1이 있으면 FAIL만 쓴다.

## 기준 SHA / 대상 SHA
- base: $BASE_SHA
- head: $HEAD_SHA

## 완료 조건 (대상 기준 커밋 ${CRIT_COMMIT_SHA:-manual}의 ${CRIT_FILE:-manual text}, blob ${CRIT_BLOB:-n/a})
$CRIT_TEXT

## 변경 파일 목록
$CHANGED

## 테스트 결과 (구현자 제공)
$TESTS_TEXT

## 미검증 항목 (구현자 제공)
$UNVER_TEXT

## 명세 관련 절 (대상 SHA 기준, ${SPEC_FILE:-none})
${V4_TEXT:-not specified}
PROMPT

# ---- integrity snapshot: must exist before Codex runs ----
snapshot() {
  local t h
  t="$(mktemp)" || return 1
  if ! {
    git -C "$ROOT" rev-parse HEAD \
    && { git -C "$ROOT" symbolic-ref -q HEAD || { [ $? -eq 1 ] && echo DETACHED; }; } \
    && echo "--index" && git -C "$ROOT" diff --cached --binary -- . ':(exclude).codex-reviews' \
    && echo "--worktree" && git -C "$ROOT" diff --binary -- . ':(exclude).codex-reviews' \
    && echo "--status" && git -C "$ROOT" status --porcelain=v1 -uall -- . ':(exclude).codex-reviews' \
    && echo "--stash" && git -C "$ROOT" stash list \
    && echo "--refs" && git -C "$ROOT" for-each-ref --format='%(refname) %(objectname)' \
    && echo "--untracked" && git -C "$ROOT" -c core.quotepath=false ls-files -o --exclude-standard -- . ':(exclude).codex-reviews' > "$t.u" \
    && cat "$t.u" && git -C "$ROOT" hash-object --stdin-paths < "$t.u"
  } > "$t"; then
    rm -f "$t" "$t.u"; return 1
  fi
  rm -f "$t.u"
  if ! h="$(sha256 < "$t")"; then rm -f "$t"; return 1; fi
  rm -f "$t"
  h="${h%% *}"
  [[ "$h" =~ ^[0-9a-f]{64}$ ]] || return 1
  printf '%s\n' "$h"
}
BEFORE="$(snapshot)" || die "integrity snapshot failed; Codex was not run"
[ -n "$BEFORE" ] || die "empty integrity snapshot; Codex was not run"

# ---- run codex: scrubbed env (allow-list), read-only, no approvals, no web search ----
CMD=( "$CODEX_BIN" -a never exec --ephemeral --sandbox read-only --ignore-user-config --ignore-rules
      -C "$ROOT" --output-schema "$SCHEMA" -o "$RUN_DIR/result.json" --color never
      -c 'web_search="disabled"' -c 'shell_environment_policy.inherit="core"' )
CODEX_DIR="$(dirname "$CODEX_BIN")"; NODE_DIR="$(dirname "$(command -v node)")"
SAFE_PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$CODEX_DIR:$NODE_DIR"
ALLOW=( "HOME=$HOME" "PATH=$SAFE_PATH" "LANG=${LANG:-en_US.UTF-8}" "TERM=dumb" "TMPDIR=${TMPDIR:-/tmp}" )
if [ -n "${CODEX_HOME:-}" ]; then ALLOW+=( "CODEX_HOME=$CODEX_HOME" ); fi
if [ -n "${CODEX_REVIEW_MODEL:-}" ]; then CMD+=( -m "$CODEX_REVIEW_MODEL" ); fi
printf '%q ' env -i "HOME=<home>" "${ALLOW[@]:1}" "${CMD[@]}" "<prompt.md via stdin>" > "$RUN_DIR/command.txt"

if env -i "${ALLOW[@]}" "${CMD[@]}" - < "$RUN_DIR/prompt.md" > "$RUN_DIR/codex.log" 2>&1; then
  CODEX_RC=0
else
  CODEX_RC=$?
fi

AFTER="$(snapshot)" || { echo "INTEGRITY: cannot re-snapshot git state; result discarded" >&2; exit 14; }
if [ "$BEFORE" != "$AFTER" ]; then echo "INTEGRITY: git state changed during review; result discarded" >&2; exit 14; fi
if [ "$CODEX_RC" -ne 0 ] || [ ! -s "$RUN_DIR/result.json" ]; then echo "codex failed (rc=$CODEX_RC); see $RUN_DIR/codex.log" >&2; exit 12; fi

VCRIT=""; if [ "$MANUAL" = 0 ]; then VCRIT="$RUN_DIR/criteria.at-commit.md"; fi
if VOUT="$(node "$CHECK" validate "$SCHEMA" "$RUN_DIR/result.json" "$TICKET" $VCRIT)"; then RC=0; else RC=$?; fi
echo "$VOUT"
# fail closed: a validator that prints nothing did not validate anything
if [ -z "$VOUT" ]; then echo "validator produced no output; result treated as invalid" >&2; exit 12; fi
if [ "$RC" -ne 12 ] && [ "$MANUAL" = 0 ]; then
  V="$(node -e 'process.stdout.write(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).verdict)' "$RUN_DIR/result.json")"
  node "$CHECK" record "$STATE_DIR" "$TICKET" "$V" > /dev/null
  node "$CHECK" write-verdict "$VERDICT_DIR" "$TICKET" "$BASE_SHA" "$HEAD_SHA" "$RUN_DIR/result.json" "$CRIT_FILE" "$CRIT_COMMIT_SHA" "$CRIT_BLOB"
  echo "verdict record: $VERDICT_DIR/$TICKET.json"
fi
if [ "$MANUAL" = 1 ]; then echo "MANUAL run: not a gate (no state, no verdict record)"; fi
echo "result: $RUN_DIR/result.json"
exit "$RC"
