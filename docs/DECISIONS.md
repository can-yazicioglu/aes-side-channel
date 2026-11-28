# Decisions

Engineering choices and why. Choices that change what Can could claim are
marked [ASK CAN] and listed at the top of REPORT.md.

## D1. Fault hook as a compile-time-guarded addition, not a new file
The fault hook reuses the firmware's own static `shift_rows` / `mix_columns`, so
it lives inside `firmware/aes_masked.c` behind `#ifdef AES_FAULT`. Without the
macro the compiler never sees it, so the normal object file is byte-for-byte
identical (proved in VERIFICATION.md). A separate file would have had to
duplicate the round functions and risk drift.

## D2. Inject the fault at the start of a round (before SubBytes)
"Corrupt one chosen state byte at a chosen round" is implemented as XOR into the
state byte before that round's SubBytes. For round 9 this is a single-byte fault
before the last MixColumns, exactly the DFA model of [S2]. SubBytes and ShiftRows
keep it a single-byte difference, so the injection point before SubBytes(9) is
equivalent for the attack to Dusart's "after ShiftRows, before MixColumns".

## D3. Drive the real C code from Python via ctypes
The campaign and end-to-end attack call the compiled firmware (`build/libaesfault.so`)
through ctypes, so the measured attack runs against the actual C implementation,
not a Python re-implementation. The pure-Python AES (`sca/aes_fault.py`) is kept
as an independent oracle only.

## D4. Independent Python oracle with an algebraic S-box
`sca/aes_fault.py` imports the S-box from `sca/aes.py`, where it is built
algebraically, not copied from the firmware's table. So the oracle shares no
code or constants with the C path and agreement is real evidence.

## D5. DFA solver derives MixColumns behaviour, does not hard-code it blindly
The solver enumerates single-byte MixColumns input patterns and the resulting
output-difference coefficients. A wrong coefficient is caught by the known-key
check and by a dedicated planted-bug test, so the analysis cannot silently use
the wrong matrix.

## D6. [ASK CAN] Git identity
Only the assistant identity was configured, which must not appear in history.
Commits use `Can Yazicioglu <can-yazicioglu@users.noreply.github.com>` (GitHub's
privacy address) as a placeholder. The branch is not merged; it can be rewritten
to any name/email Can prefers before GO PUBLIC.

## D7. [ASK CAN] FIPS 197 citation recorded without opening the NIST page
The NIST page needed an approval that was not granted while Can was away. The
cipher facts used are verified computationally instead (SOURCES [S4]). Parked to
confirm the citation string.

## D8. PUBLISH stays at "ask" despite "publish whenever you want"
The pasted prompt sets PUBLISH: ask with a GO PUBLIC gate; the chat message said
"publish whenever you want". Since this is a public repo tied to Can's name, the
conservative reading wins: push the work branch (nothing lost), but open no pull
request, merge nothing, and leave `main`, the description and topics untouched
until Can types GO PUBLIC. Easily overridden by Can saying "auto".
