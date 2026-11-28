# Progress: simulated fault-injection campaign

Branch: `fault-campaign`. Everything simulated; no chip is glitched.
A new chat can continue from this file plus the repository alone.

## Parked questions for Can (also at the top of REPORT_B)
- Git identity: commits use `Can Yazicioglu <can-yazicioglu@users.noreply.github.com>`
  as a placeholder; say if you want a different name/email (branch can be
  rewritten before anything merges).
- PUBLISH: held at "ask". Branch is pushed; no PR/merge/description/tag until you
  type GO PUBLIC. Say "auto" to merge automatically once the release audit passes.
- FIPS 197 page needed an approval that went unanswered; citation recorded from
  the standard's identifiers and verified computationally. Confirm if you want.

## Done
- Phase 0: read the whole repo; baseline recorded and reproduced; primary
  sources read and recorded (docs/SOURCES.md); docs/FAULT_PLAN.md,
  docs/FAULT_NOTES.md, docs/DECISIONS.md written. Gate 0.
- Phase 1: fault hook `aes128_encrypt_fault` behind `#ifdef AES_FAULT`; normal
  build proved byte-identical; independent Python oracle (sca/aes_fault.py);
  ctypes loader (sca/caes.py); oracle cross-check for every round/byte and a
  deterministic planted-bug test (tests/test_fault.py). Gate 1.

- Phase 2: documented simulated target model (sca/target_model.py); generic
  resumable campaign runner with a simulated backend and a hardware stub
  (sca/campaign.py); CSV + PNG outcome map (sca/outcome_map.py); independent
  recount (experiments/recount_campaign.py). Crash-resume and recount oracles
  pass (tests/test_campaign.py). Gate 2.

- Phase 3: DFA for single-byte faults before the last MixColumns (sca/dfa.py),
  all tables derived from the real cipher. Recovers the master key for every
  tested key; sanity checks (wrong round, no fault, wrong MixColumns
  coefficient) fail as required (tests/test_dfa.py). Measured full-key fault
  count over 2000 trials (20 seeds x 100 keys): median 13, IQR 11-17, max 39,
  every trial correct; well under Dusart's < 50, far above Piret-Quisquater's 2
  (weaker round-9 model). Deterministic across two runs. Gate 3.

- Phase 4: end-to-end attack (experiments/fault_end_to_end.py) scans the grid,
  locates the fault region, collects faulty ciphertexts, keeps the exploitable
  round-9 ones, recovers the key and checks it; exits non-zero on a wrong key.
  Gate 4.

- Phase 6: README "Fault injection (simulated)" section (result table + heat
  map + reproduce command + simulated disclaimer); docs/FAULT_EXPLAINER.md
  (worked maths, 30-minute path, 20 interview Q&A); docs/CLAIMS.md with a
  regeneration check (experiments/check_claims.py); REPORT.md. Gate 6.

- Phase 5 (stretch): redundancy countermeasure in firmware
  (aes128_encrypt_redundant) that defeats the single-fault DFA, with the
  identical-double-fault bypass documented (docs/COUNTERMEASURE.md,
  tests/test_countermeasure.py); fixed-vs-random TVLA (sca/tvla.py) showing
  unmasked first-order leakage, masking stopping it, and the second-order test
  breaking the masking (tests/test_tvla.py). README/CLAIMS updated. Gate 5.

- Phase 7: fresh-eyes review complete (two rounds). Round 1 (code): no
  correctness bugs; two verification-strength fixes. Round 2 (docs): no number
  or claim wrong; three low-severity wording fixes. All six findings fixed and
  re-verified; recorded in docs/REVIEW.md.
- Phase 8: release audit PASSES on a fresh clone (-Werror, ASan/UBSan, secrets,
  licence, links, codespell, clean git history). GitHub publish (PR, merge,
  description, v0.2.0 tag) held until GO PUBLIC.

## Done - everything except the GitHub publish
- All phases 0-8 complete and verified. Minimum set and the Phase 5 stretch done.
  Release audit passes on a fresh clone.

## Waiting on Can
- GO PUBLIC (or auto) to open the PR, merge linear, tag v0.2.0, set the repo
  description and topics, and check the rendered README. Until then the branch is
  pushed and nothing is merged.
- Confirm git identity and the FIPS 197 citation (parked items in REPORT.md).

## How to reproduce so far
- `make test` - C test + Python unit tests (existing).
- `make sim` - regenerate the existing README table (~90 s).
- `make fault-test` - Phase 1 oracle (C hook vs Python mirror).
- `scripts/gate.sh 0` / `scripts/gate.sh 1` - re-run the phase gates.
