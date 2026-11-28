#!/usr/bin/env bash
# Release audit (the last gate). Fresh-clone the current branch into a temporary
# folder, build and run everything from scratch, compare results, run the
# sanitizers, and run the link / spell / licence / secret / history checks.
# Everything is simulated; this drives no hardware.
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
FAIL=0
note() { echo "  [ok]   $1"; }
bad()  { echo "  [FAIL] $1"; FAIL=1; }

echo "== Release audit: branch $BRANCH =="

# --- 1. fresh clone ------------------------------------------------------- #
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
echo "-- fresh clone into $TMP"
git clone -q --branch "$BRANCH" "file://$ROOT/.git" "$TMP/clone" || { bad "clone failed"; exit 1; }
cd "$TMP/clone"

# --- 2. build and run everything from scratch ----------------------------- #
echo "-- build + tests + attack + claims (from scratch)"
make c-test            >/tmp/ra_ctest 2>&1 && note "C test" || { bad "C test"; tail -5 /tmp/ra_ctest; }
make test              >/tmp/ra_test  2>&1 && note "full test suite" || { bad "test suite"; tail -15 /tmp/ra_test; }
make attack            >/tmp/ra_atk   2>&1 && note "end-to-end attack" || { bad "attack"; tail -10 /tmp/ra_atk; }
python3 experiments/check_claims.py >/tmp/ra_claims 2>&1 && note "README numbers regenerate" || { bad "claims"; tail -10 /tmp/ra_claims; }

# --- 3. results match the committed ones ---------------------------------- #
echo "-- committed results reproduce"
cp experiments/results.json /tmp/ra_sim_committed.json
python3 experiments/run_all.py >/dev/null 2>&1
diff -q /tmp/ra_sim_committed.json experiments/results.json >/dev/null && note "sim results.json unchanged" || bad "sim results.json changed"
cp experiments/dfa_fault_counts.json /tmp/ra_dfa_committed.json
python3 experiments/dfa_fault_counts.py >/dev/null 2>&1
diff -q /tmp/ra_dfa_committed.json experiments/dfa_fault_counts.json >/dev/null && note "dfa_fault_counts.json reproduces" || bad "dfa_fault_counts.json changed"

# --- 4. warnings-as-errors + sanitizers on the C ------------------------- #
echo "-- compiler warnings as errors + ASan/UBSan"
gcc -std=c99 -O2 -Wall -Wextra -Werror -o /tmp/ra_wtest firmware/test_host.c firmware/aes_masked.c \
  >/tmp/ra_werr 2>&1 && note "C compiles with -Werror" || { bad "-Werror"; tail -15 /tmp/ra_werr; }
gcc -std=c99 -O1 -g -fsanitize=address,undefined -o /tmp/ra_san firmware/test_host.c firmware/aes_masked.c \
  >/tmp/ra_sanbuild 2>&1 || bad "sanitizer build"
if [ -x /tmp/ra_san ]; then
  ASAN_OPTIONS=detect_leaks=1 /tmp/ra_san >/tmp/ra_sanrun 2>&1 && note "ASan+UBSan clean" || { bad "ASan/UBSan"; tail -20 /tmp/ra_sanrun; }
fi
# sanitize the fault shared library build too
gcc -std=c99 -O1 -g -DAES_FAULT -fsanitize=address,undefined -fPIC -shared firmware/aes_masked.c -o /tmp/ra_libsan.so \
  >/tmp/ra_libsan 2>&1 && note "fault lib builds under sanitizers" || { bad "fault lib sanitizer build"; tail -10 /tmp/ra_libsan; }

# --- 5. secret scan ------------------------------------------------------- #
# (exclude this script, which legitimately contains the detector patterns)
echo "-- secret scan"
if grep -rInE "(BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN OPENSSH)" \
    --include=*.py --include=*.c --include=*.h --include=*.md --include=*.sh --include=*.json \
    --exclude=release_audit.sh . ; then
  bad "possible secret found above"
else
  note "no secrets"
fi

# --- 6. licence check ----------------------------------------------------- #
echo "-- licence"
grep -q "MIT License" LICENSE && note "MIT LICENSE present" || bad "LICENSE missing/changed"
# reused third-party code: only standard permissive deps (numpy, pytest, matplotlib)
grep -q "chipwhisperer" requirements.txt && note "chipwhisperer kept commented (capture only)" || true

# --- 7. local links / images exist --------------------------------------- #
echo "-- local links and images"
MISSING=0
for img in $(grep -rhoE '\]\(([^)]+\.(png|csv|json|md))\)' README.md docs/*.md 2>/dev/null | sed -E 's/.*\(([^)]+)\)/\1/'); do
  case "$img" in http*) continue;; esac
  [ -f "$img" ] || { echo "    missing: $img"; MISSING=1; }
done
[ "$MISSING" -eq 0 ] && note "referenced local files exist" || bad "a referenced local file is missing"

# --- 8. spell check (best effort) ---------------------------------------- #
echo "-- spell check (best effort)"
if command -v codespell >/dev/null 2>&1; then
  codespell -q 3 README.md docs/ >/tmp/ra_spell 2>&1 && note "codespell clean" || { echo "    codespell notes:"; cat /tmp/ra_spell; }
else
  echo "    codespell not installed; skipped (pip install codespell to enable)"
fi

# --- 9. git history: no AI-use lines or co-author trailers ---------------- #
echo "-- git history clean of AI-use / co-author lines"
cd "$ROOT"
BASE="$(git merge-base origin/main "$BRANCH" 2>/dev/null || echo "")"
RANGE="${BASE:+$BASE..}$BRANCH"
if git log --format='%an%n%ae%n%B' $RANGE | grep -iE "co-authored-by|generated with|claude|anthropic|ai-assisted|chatgpt|copilot" ; then
  bad "AI-use or co-author line found in history above"
else
  note "history clean"
fi

echo ""
if [ "$FAIL" -ne 0 ]; then echo "RELEASE AUDIT: FAILED"; exit 1; fi
echo "RELEASE AUDIT: PASSED"
