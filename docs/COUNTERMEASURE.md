# Redundancy countermeasure (simulated)

A simple, standard defence against the DFA in this repository: compute the
encryption twice and compare; if the two results differ, suppress the output so
no faulty ciphertext leaves the device.

Implemented as `aes128_encrypt_redundant` in the test build
(`firmware/aes_masked.c`, behind `-DAES_FAULT`). On a mismatch it writes an
all-zero block instead of the ciphertext.

## What it stops

A single transient fault hits one of the two computations, the results differ,
and the output is withheld. The attacker collects no faulty ciphertexts, so the
DFA has nothing to work with. `tests/test_countermeasure.py` shows the attack
that recovers the key on the unprotected target recovering nothing here.

## What it does NOT cover

- **Identical faults in both computations.** If the same fault hits both runs
  (same round, byte and value), they agree, the check passes, and the faulty
  ciphertext leaks. The test demonstrates the key being recovered again in this
  case (`fault_both=True`). Real duplicated hardware or time-separated
  recomputation makes this harder, but a precise attacker can target both.
- **A fault on the comparison or the output stage.** If the equality check or the
  suppression itself is glitched, a faulty result can still escape. The
  countermeasure protects the cipher, not its own control flow.
- **Cost.** It doubles the encryption time (or the area, for spatial
  redundancy). It is a baseline, not a complete fault-resistant design.
- **Other fault models.** It says nothing about side-channel (power) leakage,
  which the masking in this repository addresses separately.

A stronger design combines redundancy with infective computation (so a caught
fault randomises the output rather than revealing that detection happened) and
with the masking already here, but that is beyond this repository's scope.
