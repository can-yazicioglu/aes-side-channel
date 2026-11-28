# Fresh-eyes reviews

Each round is run by a reviewer that sees only the repository, not the build
conversation. Findings and their fixes are recorded here. At least two rounds;
repeat until a round finds nothing material.

## Round 1 - code (bugs, wrong results, untested paths)

The reviewer ran `make test`, `make attack` and `check_claims.py`, confirmed the
README numbers reproduce exactly, and stress-tested the DFA (400 trials of mixed
round-8/9/10 and no-fault inputs in random order: correct key when determinable,
`None` otherwise, and zero wrong-but-non-None keys). It found no wrong result and
no correctness bug in the C AES, the fault hook, the Python oracle, the DFA, the
campaign runner or the experiments. Three issues, all about verification strength
rather than results:

**F1 [medium] - Gate 1 "normal build byte-identical" check was hollow at HEAD.**
The check compared `git show HEAD:firmware/aes_masked.c` against the working-tree
file; on a clean tree these are the same file, so it compared two identical
copies and could not catch a committed change to the normal build. The claim
itself is true (the reviewer confirmed the pre-hook baseline `e140c38` and the
current file produce byte-identical objects without `-DAES_FAULT`).
- Fix: `scripts/gate.sh` Phase-1 check now compiles the current file against the
  baseline on `origin/main` (falling back to `main`, then the root commit) and
  `cmp`s the objects. It is a real baseline comparison. Re-verified: byte-identical.

**F2 [low, latent] - `run_campaign`'s `seed` argument was logged but did not drive
the RNG** (the backend's own seed did). No observable effect, because every call
site passed a matching seed, but the per-record seed could in principle mislabel
how a log was produced.
- Fix: `run_campaign` dropped the `seed` argument and now logs
  `getattr(backend, "seed", None)` - the seed that actually drove the randomness.
  Callers updated. Verified: a backend seeded 7 logs `"seed": 7`.

**F3 [low, WIP] - `gate.sh 5` referenced `tests/test_tvla.py`, which did not exist
when the review ran** (Phase 5 TVLA was mid-implementation).
- Fix: `tests/test_tvla.py` now exists; `scripts/gate.sh 5` passes.

Outcome: no result changed. F1 and F2 strengthen the verification; F3 was a
work-in-progress gap now closed.

## Round 2 - documentation (every new sentence against the evidence and sources)

(pending)
