#!/usr/bin/env bash
# Phase gate runner. Usage: scripts/gate.sh <phase-number>
# Runs every check for that phase; on full success appends a dated PASS entry to
# docs/VERIFICATION.md. The next phase should start only after its gate passes.
set -euo pipefail
cd "$(dirname "$0")/.."
PHASE="${1:?usage: scripts/gate.sh <phase-number>}"
LOG="docs/VERIFICATION.md"
STAMP="$(date -u '+%Y-%m-%d %H:%M UTC')"
PY="python3"
declare -a RESULTS

pass() { echo "  [PASS] $1"; RESULTS+=("PASS  $1"); }
fail() { echo "  [FAIL] $1"; RESULTS+=("FAIL  $1"); FAILED=1; }
FAILED=0

check() { # check "name" command...
  local name="$1"; shift
  if "$@" >/tmp/gate_out 2>&1; then pass "$name"; else fail "$name"; echo "----"; tail -20 /tmp/gate_out; echo "----"; fi
}

echo "== Gate $PHASE ($STAMP) =="

case "$PHASE" in
  0)
    check "C test (FIPS-197 + all mask pairs)" make c-test
    check "Python unit tests" $PY -m pytest -q tests/test_sca.py
    # sim reproduces the committed README numbers exactly
    check "sim reproduces committed results.json" bash -c '
      cp experiments/results.json /tmp/committed.json
      '"$PY"' experiments/run_all.py >/dev/null
      diff -q /tmp/committed.json experiments/results.json'
    ;;
  1)
    # Normal firmware object is byte-identical to the baseline on main (the fault
    # work only adds code behind -DAES_FAULT). Both sources are compiled from the
    # SAME basename in separate dirs, so gcc embeds no filename difference; only
    # the code could differ. Falls back to the first commit if main is absent.
    check "normal build byte-identical to baseline (fault code invisible)" bash -c '
      base="$(git rev-parse origin/main 2>/dev/null || git rev-parse main 2>/dev/null || git rev-list --max-parents=0 HEAD | tail -1)"
      rm -rf build/gcheck && mkdir -p build/gcheck/orig build/gcheck/new
      git show "$base:firmware/aes_masked.c" > build/gcheck/orig/aes_masked.c
      cp firmware/aes_masked.c             build/gcheck/new/aes_masked.c
      gcc -std=c99 -O2 -Wall -Wextra -Ifirmware -c build/gcheck/orig/aes_masked.c -o build/gcheck/orig/o.o
      gcc -std=c99 -O2 -Wall -Wextra -Ifirmware -c build/gcheck/new/aes_masked.c  -o build/gcheck/new/o.o
      cmp build/gcheck/orig/o.o build/gcheck/new/o.o'
    check "existing C test still passes" make c-test
    check "fault shared library builds (-Werror)" $PY -c "from sca import caes; caes.build_lib()"
    check "C hook vs Python oracle (every round/byte) + sanity fails" $PY -m pytest -q tests/test_fault.py
    ;;
  2)
    check "campaign unit + resume + recount tests" $PY -m pytest -q tests/test_campaign.py
    ;;
  3)
    check "DFA recovers key + sanity checks that must fail" $PY -m pytest -q tests/test_dfa.py
    ;;
  4)
    check "end-to-end scan->fault->key->check" $PY -m pytest -q tests/test_end_to_end.py
    ;;
  5)
    check "countermeasure defeats DFA + TVLA" $PY -m pytest -q tests/test_countermeasure.py tests/test_tvla.py
    ;;
  6)
    check "README fault numbers regenerate exactly" $PY experiments/check_claims.py
    check "README heat map image exists" test -f experiments/campaign/heatmap.png
    check "no overclaim words in README" bash -c '! grep -niE "\b(state[ -]of[ -]the[ -]art|groundbreaking|world[- ]class|cutting[- ]edge)\b" README.md docs/FAULT_EXPLAINER.md'
    check "full test suite passes" bash -c 'make test >/dev/null 2>&1'
    ;;
  *)
    echo "unknown phase $PHASE"; exit 2 ;;
esac

{
  echo ""
  echo "## Gate $PHASE - $STAMP"
  for r in "${RESULTS[@]}"; do echo "- $r"; done
} >> "$LOG"

if [ "$FAILED" -ne 0 ]; then
  echo "GATE $PHASE FAILED"; echo "- RESULT: FAILED" >> "$LOG"; exit 1
fi
echo "- RESULT: all checks passed" >> "$LOG"
echo "GATE $PHASE PASSED"
