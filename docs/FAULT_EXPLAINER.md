# Fault injection, explained

A guide to the simulated fault-injection work in this repository: the attack,
the campaign, a fast path to understanding it, and interview questions. Pair it
with `docs/FAULT_NOTES.md` (the maths with real numbers) and `docs/SOURCES.md`
(the papers). Everything here is simulated; no chip is glitched.

## 1. How a fault before the last MixColumns leaks the key

AES-128 runs ten rounds. Rounds 1-9 are SubBytes, ShiftRows, MixColumns,
AddRoundKey; round 10 has no MixColumns. If you corrupt one byte of the state
just before the MixColumns of round 9 (the last MixColumns), that single-byte
difference is spread by MixColumns across the four bytes of one column, and the
final round carries it into exactly four ciphertext bytes (one diagonal).

Those four differences are structured. Writing `delta` for the fault as it
enters MixColumns, the four MixColumns output differences are
`(2.delta, delta, delta, 3.delta)` in some rotation (a column of the MixColumns
matrix; this is its first column, for a fault in row 0). Through the final SubBytes and AddRoundKey, each affected ciphertext
byte `c` satisfies

    c XOR c_faulty = S(a) XOR S(a XOR coeff.delta)

where `a = Sinv(c XOR K10[pos])` depends only on the ciphertext and the
last-round-key byte at that position. So for each guess of the four key bytes
and the fault `delta`, you can predict the four differences and keep only the
guesses that match. One fault usually leaves a handful of candidates per column;
a second fault in the same column almost always makes it unique. Four columns
give all 16 bytes of `K10`, and the key schedule inverts to the master key.

A worked column with real numbers is in `docs/FAULT_NOTES.md`.

Why this exact spot: one round earlier (round 8) the fault diffuses to all 16
bytes, so two faults suffice (Piret-Quisquater). One round later (round 10)
there is no MixColumns, so a single byte stays a single byte and the four
equations collapse to one, which does not pin the key. Round 9 is the sweet spot
this repository attacks.

## 2. What the campaign runner does, and why real benches look like this

A real fault bench does not know in advance which glitch setting works. It scans
a grid of glitch parameters (for ChipWhisperer: `width`, `offset`, sometimes
`ext_offset`), and at each point it fires the glitch many times and classifies
what the chip did: ran normally, produced a wrong answer (a fault), or crashed
(a reset / no response). The useful settings are a small region of that grid,
found by search, and glitches are intermittent, so each point is tried several
times.

`sca/campaign.py` reproduces that shape against the simulated target:
- it sweeps named axes (here `offset`, `width`) over a grid;
- for each point and attempt it asks the backend for a response and classifies
  it as normal / fault / reset / timeout;
- it writes one JSON line per attempt, so a crashed run resumes from the log;
- it produces an outcome map (CSV) and a heat map (PNG).

The backend is swappable. The simulated backend is implemented; a hardware
backend is a clearly-marked stub, because no board is driven here. The model
(`sca/target_model.py`) chooses the faulted round from the offset and faults one
byte, so the campaign, the DFA and the end-to-end attack all hang together.

## 3. A 30-minute path

Read, in order (about 10 minutes):
1. This section 1, then the worked column in `docs/FAULT_NOTES.md`.
2. `sca/dfa.py` - the solver; start at `candidates_from_fault`.
3. `sca/target_model.py` - the documented model regions.

Run (about 5 minutes):

    make test        # all C and Python tests, including the oracles
    make attack      # the end-to-end attack prints the recovered key

Then make three small changes and watch what happens (about 15 minutes):
1. In `experiments/fault_end_to_end.py`, change `KEY` to any 16 bytes and rerun
   `make attack`. The attack still recovers it: the attack does not depend on the
   key.
2. In `sca/dfa.py`, inside the wrong-coefficient idea, or simply edit a MixColumns
   number in a copy, and run `make dfa-test`. The planted-bug test turns red,
   because the analysis now uses the wrong matrix.
3. In `experiments/fault_end_to_end.py`, change the fault round the model uses by
   editing `sca/target_model.py`'s `OFFSET_DIV`, or point the end-to-end at a
   round-10 fault, and see the DFA refuse to recover a key, because a round-10
   fault changes only one ciphertext byte.

## 4. Twenty questions an interviewer could ask

1. **What is a fault attack?** Deliberately disturbing a computation (voltage,
   clock, laser, EM) so it produces a wrong result that leaks a secret.
2. **What is DFA?** Differential fault analysis: compare a correct and a faulty
   output of the same computation and use the difference to recover the key.
3. **Where do you inject the fault here, and why?** One byte just before the last
   MixColumns (round 9). It spreads to four ciphertext bytes with a known
   structure that pins four last-round-key bytes.
4. **Why not round 10?** No MixColumns there, so one bad byte stays one bad byte;
   the four equations you need collapse to one and the key is not determined.
5. **Why does Piret-Quisquater need only 2 faults?** Their fault is one round
   earlier and diffuses to all 16 bytes, so each fault constrains the whole key.
6. **How many faults do you need, and does it match the source?** Median 13 for
   the full key over 2000 trials; Dusart et al. bound the same model under 50, so
   it agrees. The difference from the 2-fault figure is the weaker round-9 model.
7. **How do you go from the last round key to the master key?** Invert the AES-128
   key schedule; K10 alone determines the master key.
8. **What does one fault actually give you?** Candidate values for the four key
   bytes of one column (a ShiftRows diagonal), usually a small set.
9. **How do you combine faults?** Intersect the candidate sets for each column
   across faults until one value remains.
10. **How do you know which four key bytes a fault constrains?** From the four
    ciphertext positions that differ; they map back through ShiftRows to one
    column.
11. **What is the MixColumns matrix and where does it enter?** The fixed 2/3/1/1
    circulant; its coefficients are the `coeff` in the difference equation and
    decide the `(2.delta, delta, delta, 3.delta)` spread (its first column).
12. **Why is the target "a model, not a chip"?** There is no hardware; a
    documented function maps glitch parameters to outcomes so the whole pipeline
    is reproducible.
13. **What are the campaign outcome classes?** normal, fault, reset (no response),
    timeout.
14. **Why log every attempt as JSON?** So a crashed campaign resumes from the log
    and a second script can recount outcomes independently.
15. **How is the result reproducible?** Fixed seeds, pinned versions, the full
    measurement run twice gives identical numbers, and every README number has a
    command.
16. **How do you know the C fault hook is correct?** An independent pure-Python
    AES with an algebraically-built S-box produces the identical faulty
    ciphertext for every round and byte.
17. **What sanity checks must fail?** Wrong-round faults, no-fault pairs and a
    planted wrong MixColumns coefficient all fail to recover the key; a planted
    wrong S-box is detected by the oracle.
18. **What is the hardest part of a real version of this attack?** Getting a
    clean, repeatable single-byte fault at the right moment; the DFA maths is the
    easy part.
19. **What countermeasure stops it, and what does it miss?** Redundancy (compute
    twice, compare, suppress the output on mismatch) stops a single fault; it does
    not stop identical faults in both computations or faults on the comparison.
20. **What would you do next?** The redundancy countermeasure and a fixed-vs-random
    TVLA are already here (simulated); next is running the campaign and the TVLA
    on a real ChipWhisperer target, then double-fault attacks that defeat the
    redundancy, and a 16-mask scheme.
