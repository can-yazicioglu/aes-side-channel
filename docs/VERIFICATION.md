# Verification log

Each phase ends with `scripts/gate.sh <n>`, which runs every check for that
phase and appends a dated entry below. The next phase starts only after its gate
passes. Everything here is on the simulated target.

Baseline recorded before any change (Phase 0):
- Toolchain: gcc 13.3.0, Python 3.13, numpy 2.5.3, pytest 9.1.1 (also recorded
  per-run in `docs/ENVIRONMENT.md`).
- `make c-test`: FIPS-197 vector and all 65,536 mask pairs agree.
- `make test`: 4 Python unit tests pass.
- `make sim`: regenerates `experiments/results.json`; byte-identical to the
  committed file (the four README rows reproduce exactly).

## Gate 0 - 2026-11-28 21:17 UTC
- PASS  C test (FIPS-197 + all mask pairs)
- PASS  Python unit tests
- PASS  sim reproduces committed results.json
- RESULT: all checks passed

## Gate 1 - 2026-11-28 21:19 UTC
- PASS  normal build byte-identical (fault hook invisible)
- PASS  existing C test still passes
- PASS  fault shared library builds (-Werror)
- PASS  C hook vs Python oracle (every round/byte) + sanity fails
- RESULT: all checks passed

## Gate 2 - 2026-11-28 21:26 UTC
- PASS  campaign unit + resume + recount tests
- RESULT: all checks passed

## Gate 3 - 2026-11-28 21:35 UTC
- PASS  DFA recovers key + sanity checks that must fail
- RESULT: all checks passed

## Gate 4 - 2026-11-28 21:37 UTC
- PASS  end-to-end scan->fault->key->check
- RESULT: all checks passed

## Gate 6 - 2026-11-28 21:41 UTC
- PASS  README fault numbers regenerate exactly
- PASS  README heat map image exists
- PASS  no overclaim words in README
- PASS  full test suite passes
- RESULT: all checks passed

## Gate 5 - 2026-11-28 21:56 UTC
- PASS  countermeasure defeats DFA + TVLA
- RESULT: all checks passed

## Gate 6 - 2026-11-28 21:58 UTC
- PASS  README fault numbers regenerate exactly
- PASS  README heat map image exists
- PASS  no overclaim words in README
- PASS  full test suite passes
- RESULT: all checks passed
