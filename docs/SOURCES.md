# Sources

Every source relied on by the fault-injection work, with what was taken
from it and how far it was read. A source marked **not read** carries no
claim anywhere in the repository.

Read status is one of: **read in full**, **read in part**, **not read**.
Dates are the day the source was opened (UTC).

---

## Primary: differential fault analysis

### [S1] Piret & Quisquater, CHES 2003 — DFA technique against SPN structures
- G. Piret and J.-J. Quisquater, "A Differential Fault Attack Technique
  against SPN Structures, with Application to the AES and KHAZAD",
  Cryptographic Hardware and Embedded Systems (CHES 2003), LNCS vol. 2779,
  pp. 77-88, Springer.
- DOI: 10.1007/978-3-540-45238-6_7
- URL: https://link.springer.com/chapter/10.1007/978-3-540-45238-6_7
  (open PDF: https://link.springer.com/content/pdf/10.1007/978-3-540-45238-6_7.pdf)
- Opened: 2026-11-28. **Read in part** (fault model, fault counts, key-recovery
  outline; via the Springer open PDF).
- Taken from it: the fault model is a *random single-byte* fault with an
  *unknown, uniformly distributed value* and a position the attacker does not
  choose. The headline AES-128 result needs **2 faulty ciphertexts** when the
  fault falls between the antepenultimate and the penultimate MixColumns (i.e.
  entering round 8), because that single byte then diffuses through two
  MixColumns to all 16 state bytes. KHAZAD needs 3. This is the stronger
  (earlier-round) model; it is *not* the model implemented here (see [S2]).

### [S2] Dusart, Letourneux & Vivolo, 2003 — DFA on AES (round-9 fault)
- P. Dusart, G. Letourneux, O. Vivolo, "Differential Fault Analysis on A.E.S.".
- URL: https://arxiv.org/abs/cs/0301020 (PDF: https://arxiv.org/pdf/cs/0301020v1)
  Also published at ACNS 2003, LNCS 2846.
- Opened: 2026-11-28. **Read in part** (Sections 3-4 fault model and key
  recovery; arXiv version).
- Taken from it: this is the model implemented here. A single-byte fault with
  unknown value injected **before the last MixColumns** (MixColumns of round 9)
  spreads across one column; after AddRoundKey the four differences are
  (2e, e, e, 3e) with the coefficients 2,1,1,3 coming from a column of the
  MixColumns matrix. Each byte yields an equation s(x + c.e) + s(x) = e' with
  c in {2,1,1,3}. Each fault therefore constrains **four last-round-key bytes**
  (one ShiftRows diagonal). Candidate sets are intersected across faults until
  each byte is unique. Reported counts: a worked example uses 5 faults to fix
  one group of 4 bytes; the paper's program "found the full AES-128 key by
  analysing less than 50 ciphertexts", and about ten ciphertexts to get four
  round-10 key bytes without known fault locations. The master key is recovered
  from K10 by inverting the key schedule (their Remark 1: K10 alone suffices for
  AES-128). These numbers are the prediction our measurement is compared against.

### [S3] Tunstall, Mukhopadhyay & Ali, 2009/2011 — DFA with a single fault
- M. Tunstall, D. Mukhopadhyay, S. Ali, "Differential Fault Analysis of the
  Advanced Encryption Standard using a Single Fault", IACR ePrint 2009/575;
  short version WISTP 2011.
- URL: https://eprint.iacr.org/2009/575
- Opened: 2026-11-28. **Read in part** (abstract and result statement only).
- Taken from it: a single random byte fault at the *input of round 8* reduces
  the AES-128 key to about 2^8 candidates, finished by brute force. Used only
  for the "how many faults do published attacks need" comparison, not relied on
  for any implemented algorithm.

## Primary: the cipher

### [S4] FIPS 197 — Advanced Encryption Standard
- National Institute of Standards and Technology, FIPS PUB 197,
  "Advanced Encryption Standard (AES)", first issued 2001-11-26
  (updated 2023, FIPS 197-upd1).
- URL: https://csrc.nist.gov/pubs/fips/197/final
- Opened: 2026-11-28. **Read in part** — the NIST page itself required an
  approval that was not granted this session, so the citation is recorded from
  the standard's well-known identifiers. The content relied on (the S-box, the
  round structure, the key schedule, and the Appendix B worked example
  2b7e1516... / 3243f6a8... -> 3925841d...) is **verified computationally** in
  this repository by `firmware/test_host.c` and the Python oracles, which is a
  stronger check than reading the text. If any detail cannot be reconciled with
  an official copy, the dependent claim is withdrawn.

## Supporting: campaign design

### [S5] ChipWhisperer documentation — glitch campaigns (GlitchController)
- NewAE Technology, ChipWhisperer documentation, glitch tutorials and the
  `GlitchController` API.
- URL: https://chipwhisperer.readthedocs.io/ (fault tutorials; `GlitchController`
  with groups e.g. ["success"/"fault", "reset", "normal"] over parameters such as
  width / offset / ext_offset, swept across ranges and plotted as a heat map).
- Opened: 2026-11-28. **Read in part** (fault tutorials and GlitchController
  parameter/outcome model, via readthedocs and rtfm.newae.com).
- Taken from it: the justification for the campaign runner's shape — named
  parameter axes, a swept grid, per-point outcome classes
  (normal / fault / reset / timeout) and a heat map over the grid. Our runner
  reproduces that structure against a simulated backend; no board is used.

## Supporting: leakage assessment (stretch goal only)

### [S6] Goodwill, Jun, Jaffe & Rohatgi, 2011 — TVLA
- G. Goodwill, B. Jun, J. Jaffe, P. Rohatgi, "A testing methodology for
  side-channel resistance validation", NIST Non-Invasive Attack Testing
  Workshop (NIAT), 2011.
- URL: https://csrc.nist.gov/csrc/media/events/non-invasive-attack-testing-workshop/documents/08_goodwill.pdf
  (mirror: https://www.rambus.com/wp-content/uploads/2015/08/a-testing-methodology-for-side-channel-resistance-validation.pdf)
- Opened: 2026-11-28. **Read in part** (method and thresholds, via the Rambus/CRI
  mirror).
- Taken from it: the fixed-vs-random non-specific Welch two-tailed t-test, the
  |t| > 4.5 decision threshold, and the practice of repeating the test on two
  independent data sets and requiring both to flag the same point.

### [S7] Schneider & Moradi, CHES 2015 — leakage assessment in practice
- T. Schneider, A. Moradi, "Leakage Assessment Methodology - a clear roadmap
  for side-channel evaluations", CHES 2015, LNCS 9293.
- DOI: 10.1007/978-3-662-48324-4_25
- URL: https://link.springer.com/chapter/10.1007/978-3-662-48324-4_25
- Opened: 2026-11-28. **Read in part** (abstract and t-test formulation).
- Taken from it: the later, more careful statement of the univariate Welch
  t-test and the caution that a pass only means "no leakage detected with this
  many traces", not "no leakage". Used for the stretch TVLA write-up only.
