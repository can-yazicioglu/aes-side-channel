"""Differential fault analysis for a single-byte fault before the last
MixColumns of AES-128 (the model of Dusart-Letourneux-Vivolo, [S2]).

A single-byte fault entering MixColumns of round 9 spreads to one column, so
exactly four ciphertext bytes (one diagonal after the final ShiftRows) differ.
For each affected byte, `S(a) XOR S(a XOR delta_row) = observed_diff`, where `a`
is the pre-final-SubBytes byte, recoverable from the ciphertext and a guessed
last-round-key byte. Intersecting candidate key quadruples across faults pins
down the last round key; inverting the key schedule yields the master key.

Every table here is derived from the real cipher operations in sca.aes_fault
(S-box, ShiftRows, MixColumns), so a wrong constant cannot silently pass.
"""
import itertools
import numpy as np

from .aes import SBOX as _SBOX
from .aes_fault import INV_SBOX as _INV_SBOX, _shift_rows, _mix_columns, inv_key_schedule_master_from_last

SBOX = np.asarray(_SBOX, dtype=np.uint8)
INV_SBOX = np.asarray(_INV_SBOX, dtype=np.uint8)


def _shiftrows_source():
    """s[j] = index that ends at position j after ShiftRows (so SRinv(p)=s[p])."""
    s = np.arange(16, dtype=np.uint8)
    _shift_rows(s)
    return [int(x) for x in s]


SR_SRC = _shiftrows_source()                      # SRinv: ct position -> pre-ShiftRows index
# group (column at MixColumns-9 output) -> the 4 ciphertext positions, sorted
GROUPS = {}
for p in range(16):
    col = SR_SRC[p] // 4
    GROUPS.setdefault(col, []).append(p)
for col in GROUPS:
    GROUPS[col].sort()
# for each ciphertext position: its row within the MixColumns output column
ROUT = {p: SR_SRC[p] % 4 for p in range(16)}


def _mix_single(rin, delta):
    """Output column difference (4 bytes) for a single-byte input diff `delta`
    at row `rin`, using the real MixColumns."""
    state = np.zeros(16, dtype=np.uint8)
    state[rin] = delta
    _mix_columns(state)
    return [int(state[r]) for r in range(4)]


# Precompute every single-byte MixColumns input -> output-column difference, so
# the solver does table lookups instead of recomputing MixColumns per fault.
# OUTDIFF[rin][delta] = (d0, d1, d2, d3) at the four output rows.
OUTDIFF = [[tuple(_mix_single(rin, delta)) for delta in range(256)] for rin in range(4)]


# S-box difference table: DDT[delta][obs] = list of `a` with S(a)^S(a^delta)==obs
def _build_ddt():
    ddt = [dict() for _ in range(256)]
    for delta in range(1, 256):
        for a in range(256):
            obs = int(SBOX[a]) ^ int(SBOX[a ^ delta])
            ddt[delta].setdefault(obs, []).append(a)
    return ddt


_DDT = _build_ddt()


def diff_positions(correct, faulty):
    return [i for i in range(16) if correct[i] != faulty[i]]


def _group_of(positions):
    """Return the column if all positions map to one MixColumns column, else None."""
    cols = {SR_SRC[p] // 4 for p in positions}
    return cols.pop() if len(cols) == 1 else None


def candidates_from_fault(correct, faulty):
    """Candidate last-round-key quadruples for the one group this fault hits.

    Returns (col, set_of_quads) where each quad is a tuple of key bytes aligned
    to GROUPS[col] (sorted ct positions). Returns (None, None) if the fault is
    not a usable single-column (4-byte) fault.
    """
    P = diff_positions(correct, faulty)
    if len(P) != 4:
        return None, None
    col = _group_of(P)
    if col is None:
        return None, None
    positions = GROUPS[col]  # sorted, canonical order
    obs = {p: correct[p] ^ faulty[p] for p in positions}
    quads = set()
    for rin in range(4):
        for delta in range(1, 256):
            outdiff = OUTDIFF[rin][delta]
            per_pos = []
            ok = True
            for p in positions:
                dpos = outdiff[ROUT[p]]
                if dpos == 0:
                    ok = False
                    break
                sols = _DDT[dpos].get(obs[p])
                if not sols:
                    ok = False
                    break
                per_pos.append([correct[p] ^ int(SBOX[a]) for a in sols])
            if not ok:
                continue
            for combo in itertools.product(*per_pos):
                quads.add(tuple(combo))
    return col, quads


def recover_last_round_key(correct, faulty_list):
    """Recover K10 (16 bytes) from a correct ciphertext and faulty ciphertexts.

    Returns (k10_bytes_or_None, info). `info` has per-group candidate counts and
    the number of usable faults consumed.
    """
    group_cands = {}   # col -> set of quads (intersection so far)
    usable = 0
    for faulty in faulty_list:
        col, quads = candidates_from_fault(correct, bytes(faulty))
        if col is None:
            continue
        usable += 1
        if col not in group_cands:
            group_cands[col] = quads
        else:
            group_cands[col] &= quads
    info = {"usable_faults": usable,
            "group_candidate_counts": {c: len(group_cands[c]) for c in group_cands}}
    if set(group_cands) != set(GROUPS):
        return None, info
    if any(len(v) != 1 for v in group_cands.values()):
        return None, info
    k10 = [0] * 16
    for col, quads in group_cands.items():
        quad = next(iter(quads))
        for p, kb in zip(GROUPS[col], quad):
            k10[p] = kb
    return bytes(k10), info


def recover_master_key(correct, faulty_list):
    """Full attack: recover the master key (or None if not yet determined)."""
    k10, info = recover_last_round_key(correct, faulty_list)
    if k10 is None:
        return None, info
    master = bytes(inv_key_schedule_master_from_last(np.frombuffer(k10, dtype=np.uint8)))
    return master, info


def solve_stream(correct, faulty_stream):
    """Feed faults one at a time; return (usable_faults_until_solved_or_None,
    master_key_or_None). Verifies recovery and counts in one pass."""
    group_cands = {}
    usable = 0
    for faulty in faulty_stream:
        col, quads = candidates_from_fault(correct, bytes(faulty))
        if col is None:
            continue
        usable += 1
        group_cands[col] = quads if col not in group_cands else (group_cands[col] & quads)
        if set(group_cands) == set(GROUPS) and all(len(v) == 1 for v in group_cands.values()):
            k10 = [0] * 16
            for c, qs in group_cands.items():
                for p, kb in zip(GROUPS[c], next(iter(qs))):
                    k10[p] = kb
            master = bytes(inv_key_schedule_master_from_last(
                np.frombuffer(bytes(k10), dtype=np.uint8)))
            return usable, master
    return None, None


def faults_needed(correct, faulty_stream):
    """Feed faulty ciphertexts one at a time; return how many *usable* faults
    were needed until the whole last round key is uniquely determined, or None
    if the stream ran out first."""
    group_cands = {}
    usable = 0
    for faulty in faulty_stream:
        col, quads = candidates_from_fault(correct, bytes(faulty))
        if col is None:
            continue
        usable += 1
        group_cands[col] = quads if col not in group_cands else (group_cands[col] & quads)
        if set(group_cands) == set(GROUPS) and all(len(v) == 1 for v in group_cands.values()):
            return usable
    return None
