# Claims and their backing

Every new factual statement or number introduced by the fault-injection work,
and what backs it. `python experiments/check_claims.py` regenerates the
quantitative results and fails if any README number differs.

| # | Claim (README / docs) | Backed by |
|---|---|---|
| 1 | A single-byte fault before the last MixColumns spreads to exactly four ciphertext bytes | `tests/test_fault.py::test_round9_single_byte_fault_touches_four_ct_bytes`; [S2] |
| 2 | The DFA reads the last round key four bytes at a time from correct/faulty pairs | `sca/dfa.py`; `tests/test_dfa.py`; [S2] |
| 3 | The master key is recovered by inverting the key schedule from K10 | `sca/aes_fault.py::inv_key_schedule_master_from_last`; `tests/test_dfa.py::test_recovered_last_round_key_inverts_to_master`; [S2] |
| 4 | Median faults for the full key = 13 | `experiments/dfa_fault_counts.py` -> `dfa_fault_counts.json`; `check_claims.py` |
| 5 | 25th-75th percentile = 11-17 | same |
| 6 | Maximum = 39 | same |
| 7 | 2000 / 2000 trials recover the correct key | `experiments/dfa_fault_counts.py` asserts zero mismatches; `check_claims.py` |
| 8 | Dusart et al. bound the same model under 50 faulty ciphertexts | [S2] (docs/SOURCES.md) |
| 9 | Piret-Quisquater reach the key in 2 faults with a stronger round-8 fault | [S1] (docs/SOURCES.md) |
| 10 | The outcome map has a weak-glitch NORMAL band, a FAULT region selected by offset, and a too-strong RESET band | `tests/test_campaign.py::test_fault_and_reset_regions_match_model`; `sca/target_model.py` |
| 11 | The test-only fault hook leaves the normal build byte-for-byte unchanged | Gate 1 byte-identical check (`scripts/gate.sh 1`); `docs/VERIFICATION.md` |
| 12 | An independent Python AES oracle gives the identical faulty ciphertext for every round and byte | `tests/test_fault.py::test_fault_hook_every_round_and_byte` |
| 13 | The end-to-end command scans, recovers the key and checks it, exiting non-zero on a wrong key | `experiments/fault_end_to_end.py`; `tests/test_end_to_end.py` |
| 14 | A wrong round, a no-fault pair, and a wrong MixColumns coefficient all fail to recover the key | `tests/test_dfa.py` (three sanity tests) |
| 15 | All fault-injection results are simulated; no hardware is glitched | No hardware backend is implemented (`sca/campaign.py::HardwareBackend` is a stub) |
| 16 | A redundancy countermeasure catches the single fault, suppresses the output, and the DFA then fails | `tests/test_countermeasure.py::test_countermeasure_defeats_the_dfa`; `docs/COUNTERMEASURE.md` |
| 17 | An identical fault in both computations bypasses the countermeasure | `tests/test_countermeasure.py::test_limitation_identical_fault_in_both_computations_bypasses_it` |
| 18 | TVLA: unmasked leaks at first order; masking stops first-order leakage; the second-order test breaks the masking | `tests/test_tvla.py`; `experiments/run_tvla.py`; [S6], [S7] |

Regenerate everything and check the numbers:

    python experiments/check_claims.py
