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

Latest result per gate (gates were re-run as later phases landed; the full
dated history is in the git log). All on 2026-11-28 UTC.

## Gate 0 - baseline
- PASS  C test (FIPS-197 + all mask pairs)
- PASS  Python unit tests
- PASS  sim reproduces committed results.json

## Gate 1 - fault hook
- PASS  normal build byte-identical to baseline (fault code invisible)
- PASS  existing C test still passes
- PASS  fault shared library builds (-Werror)
- PASS  C hook vs Python oracle (every round/byte) + sanity fails

## Gate 2 - campaign
- PASS  campaign unit + resume + recount tests

## Gate 3 - DFA
- PASS  DFA recovers key + sanity checks that must fail

## Gate 4 - end to end
- PASS  end-to-end scan->fault->key->check

## Gate 5 - countermeasure + TVLA (stretch)
- PASS  countermeasure defeats DFA + TVLA

## Gate 6 - documentation
- PASS  README fault numbers regenerate exactly
- PASS  README heat map image exists
- PASS  no overclaim words in README
- PASS  full test suite passes
