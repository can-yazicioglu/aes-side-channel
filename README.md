# Power side-channel attack on AES-128, and a masked countermeasure

Correlation power analysis (CPA) recovers an AES-128 key from power
traces. First-order Boolean masking stops that attack; a second-order
attack breaks the masking again. This repository measures all three,
first on simulated traces and then on a real microcontroller.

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

## What is here

- `firmware/aes_masked.c`: AES-128 in C99, unmasked and masked (table
  recomputation, one mask pair per encryption). `make c-test` checks the
  FIPS-197 vector and that all 65,536 mask pairs give the same ciphertext.
- `sca/`: S-box, leakage simulator, CPA (Brier et al., CHES 2004) and
  second-order CPA with centred-product combining (Prouff et al., 2009).
- `capture/capture.py`: ChipWhisperer capture script (untested until the board arrives).
- `experiments/`: scripts that produce every number in this README.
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

## Next steps

1. Capture 5,000 unmasked traces on the Nano and fill the hardware table.
2. Run a TVLA fixed-vs-random t-test (|t| > 4.5) on both builds.
3. Replace the single mask with 16 independent masks and measure again.

## Licence

MIT
