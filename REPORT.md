# Report: simulated fault-injection campaign and DFA

Everything in this work is simulated. No chip was glitched. The target is a
documented software model.

## Parked questions for Can (please confirm)

1. **Git identity.** Commits use `Can Yazicioglu
   <can-yazicioglu@users.noreply.github.com>` as a placeholder, because the only
   configured identity was the assistant's, which must not be in history. Tell me
   the name/email you want and I will rewrite the branch before anything merges.
2. **Publishing.** Held at "ask": the `fault-campaign` branch is pushed, but no
   pull request is opened, nothing is merged, and `main`, the repo description and
   topics are untouched. Say **GO PUBLIC** to open the PR and (after the release
   audit) merge, tag `v0.2.0` and set the description; or say **auto** to do that
   automatically once the audit passes.
3. **FIPS 197 citation.** The NIST page needed an approval that went unanswered
   while you were away, so the citation is recorded from the standard's
   identifiers and the Appendix B vector is verified in code. Confirm if you want
   it checked against the NIST page.

## What was built

- A test-only fault hook in the firmware (`aes128_encrypt_fault`, behind
  `-DAES_FAULT`) that faults one state byte at a chosen round. The normal build
  is byte-for-byte unchanged.
- An independent pure-Python AES oracle (`sca/aes_fault.py`) with an algebraic
  S-box, used to cross-check the C hook, plus a ctypes loader (`sca/caes.py`).
- A documented simulated target model (`sca/target_model.py`) and a generic,
  resumable campaign runner (`sca/campaign.py`) with a simulated backend and a
  hardware stub, writing a JSON log, a CSV outcome map and a PNG heat map.
- A differential fault analysis (`sca/dfa.py`) for single-byte faults before the
  last MixColumns, recovering the last round key and the master key.
- An end-to-end attack (`experiments/fault_end_to_end.py`): scan, locate faults,
  recover the key, check it.
- A redundancy countermeasure (`aes128_encrypt_redundant`) that defeats the
  single-fault DFA, with a note on what it does not cover (`docs/COUNTERMEASURE.md`).
- A fixed-vs-random TVLA (`sca/tvla.py`) on the simulated traces, unmasked and
  masked, first and second order.
- Documentation: `README.md` section, `docs/FAULT_EXPLAINER.md`, `docs/CLAIMS.md`,
  `docs/FAULT_NOTES.md`, `docs/SOURCES.md`, `docs/FAULT_PLAN.md`,
  `docs/DECISIONS.md`, `docs/VERIFICATION.md`.

## What was verified, and how

- **Baseline untouched.** Existing `make test` passes and `make sim` regenerates
  the committed README numbers exactly (Gate 0).
- **Normal build unchanged.** The firmware object compiles byte-for-byte
  identically with and without the fault hook (Gate 1).
- **Fault hook correct.** The C hook and the independent Python oracle produce the
  identical faulty ciphertext for every round (1-10) and byte (0-15) over many
  random keys (Gate 1). A planted wrong S-box is detected.
- **DFA correct.** Recovers the master key for every tested key; wrong-round
  faults, no-fault pairs and a planted wrong MixColumns coefficient all fail to
  recover the key (Gate 3).
- **Campaign correct.** A crashed-then-resumed run reproduces the uninterrupted
  log; an independent recount agrees with the CSV; faults and resets appear only
  where the model documents them (Gate 2).
- **Countermeasure and TVLA (Gate 5).** The redundancy countermeasure makes the
  DFA fail; an identical double fault still bypasses it (documented). The TVLA
  shows the unmasked implementation leaking at first order, the masking stopping
  first-order leakage, and the second-order test breaking the masking.
- **Reproducible.** Fixed seeds; the fault-count measurement gives identical
  numbers on two runs; every headline number has a command.

## Headline numbers, each with its command

| Number | Value | Command |
|---|---|---|
| Fault hook agrees with the oracle | every round x byte | `make fault-test` |
| Faults for the full key (2000 trials) | median 13, IQR 11-17, max 39 | `python experiments/dfa_fault_counts.py` |
| Trials recovering the correct key | 2000 / 2000 | `python experiments/dfa_fault_counts.py` |
| End-to-end attack | recovers the key (~11 faults) | `make attack` |
| Redundancy countermeasure | DFA fails; double-fault bypass shown | `make countermeasure-test` |
| TVLA (simulated traces) | unmasked leaks 1st; masked leaks only 2nd | `python experiments/run_tvla.py` |
| All README fault numbers reproduce | pass | `python experiments/check_claims.py` |
| Campaign outcome map | NORMAL/FAULT/RESET regions | `python experiments/run_campaign.py` |

Source comparison: Dusart et al. [S2] bound this model under 50 faulty
ciphertexts (agrees); Piret-Quisquater [S1] need 2 with a stronger round-8 fault.

## What failed or was skipped

- Nothing was skipped. The minimum set (Phases 0-4, 6-8) and the Phase 5 stretch
  (redundancy countermeasure and TVLA) are all done and verified. No check was
  worked around; where a gate's harness had a bug (filename-dependent object
  comparison) it was fixed and the real invariant re-verified.

## Claims Can may make (each strictly true and backed by a file)

- "I built a simulated fault-injection campaign on AES-128, from a parameter scan
  to full key recovery, with no hardware." (whole repo; `sca/`, `experiments/`)
- "I implemented differential fault analysis for a single-byte fault before the
  last MixColumns, following Dusart et al., and recover the full AES-128 key."
  (`sca/dfa.py`; `tests/test_dfa.py`)
- "Over 2000 trials the attack recovers the correct key every time, needing a
  median of 13 faulty ciphertexts, consistent with the source's bound of under
  50." (`experiments/dfa_fault_counts.py`)
- "The attack code runs against the real C firmware, cross-checked by an
  independent Python implementation for every round and byte." (`tests/test_fault.py`)
- "The campaign is resumable and its outcome counts are independently
  recountable." (`tests/test_campaign.py`)
- "Adding the fault hook left the normal firmware build byte-for-byte identical."
  (Gate 1; `docs/VERIFICATION.md`)
- "I wrote sanity checks that must fail, and they do." (`tests/test_dfa.py`,
  `tests/test_fault.py`)
- "A redundancy countermeasure defeats the single-fault DFA, and I show the
  identical-double-fault case it does not cover." (`tests/test_countermeasure.py`)
- "A fixed-vs-random TVLA shows the masking stopping first-order leakage and the
  second-order test breaking it, on simulated traces." (`tests/test_tvla.py`)

## Claims Can must NOT make

- Not "I attacked a real chip" or "I glitched hardware." Everything is simulated.
- Not "novel", "first", or "state of the art". This reimplements known attacks
  (Piret-Quisquater 2003, Dusart et al. 2003) for learning.
- Not "2 faults break AES" as if that were this result. That is Piret-Quisquater's
  stronger model; this round-9 model needs a median of 13.
- Not "this breaks AES" in general. It recovers a key from a target that leaks
  faulty ciphertexts under a specific fault model; real AES with fault
  countermeasures is a different matter.
- Not any claim about the masked implementation's fault resistance; the fault work
  targets the unmasked path only.
