# Power side-channel attack on AES-128, and a masked countermeasure

[![CI](https://github.com/can-yazicioglu/aes-side-channel/actions/workflows/ci.yml/badge.svg)](https://github.com/can-yazicioglu/aes-side-channel/actions/workflows/ci.yml)

Correlation power analysis (CPA) recovers an AES-128 key from power
traces. First-order Boolean masking stops that attack; a second-order
attack breaks the masking again. This repository measures all three on
simulated traces, and is built to repeat them on a real microcontroller once
the board arrives.

## Results so far (simulated, Hamming-weight leakage + Gaussian noise)

Traces needed until all 16 key bytes rank first (median of 5 seeds):

| Noise σ | Unmasked, CPA | Masked, first-order CPA | Masked, second-order CPA |
|---:|---:|---:|---:|
| 0.5 | 20 | not broken at 20,000 | 300 |
| 1.0 | 50 | not broken at 20,000 | 500 |
| 2.0 | 100 | not broken at 20,000 | 2,000 |
| 4.0 | 500 | not broken at 20,000 | not broken at 20,000 |

Reproduce: `make sim` (about 3 minutes on a laptop).

## Results on hardware (to fill in)

| Target | Traces to recover key, unmasked | Masked, first-order | Masked, second-order |
|---|---:|---:|---:|
| ChipWhisperer-Nano (STM32F0) | _todo_ | _todo_ | _todo_ |

## Fault injection (simulated)

The active-attack counterpart to the CPA above: a simulated fault-injection
campaign and differential fault analysis (DFA). No chip is glitched. The target
is a documented software model (`sca/target_model.py`), and every number below
comes from it.

A single-byte fault injected before the last MixColumns of AES-128 spreads to
four ciphertext bytes. The DFA (Dusart, Letourneux, Vivolo, 2003) reads the last
round key four bytes at a time from correct/faulty ciphertext pairs, then
inverts the key schedule for the master key.

Faults needed for the full key (2000 trials: 20 seeds x 100 random keys):

| Metric | Value |
|---|---:|
| Median | 13 |
| 25th-75th percentile | 11-17 |
| Maximum | 39 |
| Trials recovering the correct key | 2000 / 2000 |

Dusart et al. bound this model at under 50 faulty ciphertexts; Piret and
Quisquater reach the key in 2, using a stronger fault one round earlier that
diffuses to all 16 bytes. The larger count here is expected for the round-9
model, not a weakness.

![Simulated fault-injection outcome map](experiments/campaign/heatmap.png)

One campaign over the (offset, width) grid: a weak-glitch NORMAL band, a FAULT
region whose offset selects the disturbed round, and a RESET band where the
glitch is too strong.

Reproduce (all simulated):

    make attack                              # end-to-end: scan, recover the key, check it (seconds)
    python experiments/dfa_fault_counts.py   # the fault-count table above (~25 s)
    python experiments/run_campaign.py       # the outcome map CSV and heat map

All fault-injection results come from a simulated target; no hardware was
glitched.

## Countermeasures and leakage assessment (simulated)

**Redundancy against the fault attack.** A compute-twice-and-compare
countermeasure (`aes128_encrypt_redundant`) catches the single fault and
suppresses the output, so the DFA collects nothing and fails. It does not catch
an identical fault injected into both computations; that case still leaks (see
`docs/COUNTERMEASURE.md`).

**TVLA on the power traces.** A fixed-vs-random Welch t-test (Goodwill et al.,
threshold |t| > 4.5) on the existing simulated traces, run on two independent
data sets:

| Implementation | First order | Second order (centred product) |
|---|---|---|
| Unmasked | leak (\|t\| far above 4.5) | no second share to combine |
| Masked | no leak (\|t\| below 4.5) | leak (masking broken) |

The masked implementation survives the first-order test and falls to the
second-order one, matching the CPA result above. Reproduce:

    make countermeasure-test   # redundancy defeats the DFA
    python experiments/run_tvla.py   # the TVLA table

## What is here

- `firmware/aes_masked.c`: AES-128 in C99, unmasked and masked (table
  recomputation, one mask pair per encryption). `make c-test` checks the
  FIPS-197 vector and that all 65,536 mask pairs give the same ciphertext. A
  test-only fault hook (`-DAES_FAULT`) corrupts one state byte at a chosen
  round; the normal build is byte-for-byte unchanged.
- `sca/`: S-box, leakage simulator, CPA (Brier et al., CHES 2004) and
  second-order CPA with centred-product combining (Prouff et al., 2009). Also
  the fault pieces: an independent Python AES oracle (`aes_fault.py`), the
  simulated target model (`target_model.py`), the campaign runner
  (`campaign.py`), the DFA (`dfa.py`) and the TVLA test (`tvla.py`).
- `capture/capture.py`: ChipWhisperer capture script (untested until the board arrives).
- `experiments/`: scripts that produce every number in this README, including
  the fault campaign, the DFA fault-count measurement and the end-to-end attack.
- `docs/`: sources, plan, the fault explainer, the claims table and the
  verification log.
- `tests/`: `make test` runs the C and Python tests.

## Threat model and limits (stated, not hidden)

- Simulation assumes Hamming-weight leakage and one leaking sample per
  intermediate. Real traces leak less cleanly; that is why the hardware
  table exists.
- The second-order attack assumes the attacker knows where the mask and the
  masked value leak. Finding those points blind is harder.
- The masking scheme uses one mask for all 16 bytes and rebuilds the table
  each encryption, which leaks the masks horizontally. It is a baseline to
  measure, not a recommendation.
- The fault campaign is simulated end to end. The target model is a stand-in
  for a real glitch bench: it chooses the faulted round from the glitch offset
  and faults a single byte. On real hardware the mapping from glitch parameters
  to a clean single-byte fault is far messier, which is the hard part of a real
  attack, not the DFA.
- The DFA assumes single-byte faults before the last MixColumns with an unknown
  value and position. Faults in other rounds are collected but not usable by
  this analysis; they are filtered out, not counted.

## Next steps

1. Capture 5,000 unmasked traces on the Nano and fill the hardware table.
2. Re-run the TVLA fixed-vs-random t-test (done here on simulated traces) on the
   captured hardware traces.
3. Replace the single mask with 16 independent masks and measure again.
4. Run the fault campaign on a real ChipWhisperer target (the hardware backend
   stub) and compare the fault counts with the simulated ones here.

## AI use

This repository was built with help from Anthropic's Claude,
used as a coding agent. I wrote the project specification (scope, fault
model, verification rules and acceptance criteria) and made the design and
publishing decisions. I also did the literature research with Claude's assists. Claude wrote the code, tests and documentation under my supervision and fixes, and ran independent AI review passes. I read the code, ran the full pipeline and checked the results against the cited
papers. I am responsible for every claim here, and every number can be regenerated with the commands above.

## Licence

MIT
