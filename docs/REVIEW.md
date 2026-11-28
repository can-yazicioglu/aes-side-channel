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

The reviewer reran the reproductions (`check_claims.py`, `dfa_fault_counts.py`,
`run_tvla.py`, `make attack`, `make test`), confirmed every README number
reproduces exactly (median 13, IQR 11-17, max 39, 2000/2000; the TVLA pattern;
the FAULT_NOTES worked example byte-for-byte), checked the source attributions
(2 faults -> Piret-Quisquater, under 50 -> Dusart et al.), and confirmed the two
Round-1 fixes hold. No number failed to reproduce and no claim was unbacked.
Three low-severity wording issues, all fixed:

**F4 [low] - FAULT_EXPLAINER.md gave the MixColumns spread as
`(2.delta, 3.delta, delta, delta)`.** That is a matrix row; the single-byte-fault
output difference is a matrix *column*, `(2.delta, delta, delta, 3.delta)` for a
row-0 fault. It contradicted FAULT_NOTES.md, source [S2], and the code
(`dfa.OUTDIFF[0][1] == (2, 1, 1, 3)`). Non-material to the attack (the coefficient
multiset {1,1,2,3} is unchanged and the solver enumerates all rows/deltas from the
real MixColumns), but wrong in the explainer.
- Fix: both occurrences corrected to `(2.delta, delta, delta, 3.delta)` and
  relabelled "a column of the MixColumns matrix". Verified against `dfa.OUTDIFF`.

**F5 [low] - FAULT_NOTES.md described the Piret-Quisquater fault as "between the
two last MixColumns".** That location (entering round 9) gives a 4-byte spread,
which contradicts the same sentence's "diffuses to all 16 bytes" and source [S1]
(entering round 8, before the last two MixColumns). README and FAULT_EXPLAINER
state it correctly.
- Fix: FAULT_NOTES now says "entering round 8 - before the last two MixColumns...
  diffuses through two MixColumns to all 16 bytes", matching [S1].

**F6 [very low] - README intro read as if the hardware measurement were done**
("measures all three ... then on a real microcontroller"), though no hardware
result exists (the hardware table is all _todo_).
- Fix: reworded to future tense ("built to repeat them on a real microcontroller
  once the board arrives"), consistent with the repo's "until the board arrives"
  phrasing.

Outcome: no result changed; three documentation wording fixes. The substance
(numbers, sources, backing) was confirmed correct.

## Status

Two fresh-eyes rounds complete. Both confirmed the results are correct and
reproduce exactly; neither found a wrong number or an unbacked claim. All six
findings (two verification-strength, one WIP gap, three documentation wording)
were fixed and each fix re-verified against the code and the sources. Nothing
material remained, so the review is closed here.
