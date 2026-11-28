"""Independent pure-Python AES-128 with optional single-byte fault injection.

This is the *oracle* for the C fault hook in firmware/aes_masked.c: it shares
no code with the C implementation, so agreement between the two is real
evidence, not a tautology. The S-box is imported from sca.aes, where it is
built algebraically (not copied from the C table), keeping this path
independent of the firmware's hard-coded table as well.

State layout matches the firmware: 16 bytes, column-major, state[r][c] = s[4*c+r].
ShiftRows and MixColumns are the standard AES operations; see FAULT_NOTES.md.

Fault model: `fault=(round, byte, value)` XORs `value` into state byte `byte`
at the START of `round` (before that round's SubBytes), for round in 1..10 and
byte in 0..15. For DFA before the last MixColumns, use round 9.
"""
import numpy as np
from .aes import SBOX  # algebraically derived in sca/aes.py, independent of the C table

INV_SBOX = np.zeros(256, dtype=np.uint8)
INV_SBOX[np.asarray(SBOX, dtype=np.uint8)] = np.arange(256, dtype=np.uint8)


def _xtime(a):
    a &= 0xFF
    return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else (a << 1) & 0xFF


def gmul(a, b):
    """Multiply in GF(2^8) with the AES polynomial 0x11b."""
    p = 0
    a &= 0xFF
    b &= 0xFF
    for _ in range(8):
        if b & 1:
            p ^= a
        b >>= 1
        a = _xtime(a)
    return p & 0xFF


def expand_key(key):
    """AES-128 key schedule -> 176-byte round-key array (uint8)."""
    key = np.asarray(bytearray(key), dtype=np.uint8)
    assert key.shape == (16,)
    rk = np.zeros(176, dtype=np.uint8)
    rk[:16] = key
    rcon = 1
    for i in range(16, 176, 4):
        t = rk[i - 4:i].copy()
        if i % 16 == 0:
            t = np.array([SBOX[t[1]] ^ rcon, SBOX[t[2]], SBOX[t[3]], SBOX[t[0]]], dtype=np.uint8)
            rcon = _xtime(rcon)
        rk[i:i + 4] = rk[i - 16:i - 12] ^ t
    return rk


def _sub_bytes(s):
    for i in range(16):
        s[i] = SBOX[s[i]]


def _shift_rows(s):
    # row r (bytes r, 4+r, 8+r, 12+r) rotated left by r
    for r in range(1, 4):
        row = [s[r], s[4 + r], s[8 + r], s[12 + r]]
        row = row[r:] + row[:r]
        s[r], s[4 + r], s[8 + r], s[12 + r] = row


def _mix_columns(s):
    for c in range(0, 16, 4):
        a, b, d, e = int(s[c]), int(s[c + 1]), int(s[c + 2]), int(s[c + 3])
        s[c] = gmul(2, a) ^ gmul(3, b) ^ d ^ e
        s[c + 1] = a ^ gmul(2, b) ^ gmul(3, d) ^ e
        s[c + 2] = a ^ b ^ gmul(2, d) ^ gmul(3, e)
        s[c + 3] = gmul(3, a) ^ b ^ d ^ gmul(2, e)


def _add_round_key(s, rk, off):
    for i in range(16):
        s[i] ^= rk[off + i]


def encrypt(rk, pt, fault=None):
    """Encrypt one 16-byte block. `fault=(round, byte, value)` or None.

    Returns a 16-byte uint8 ciphertext. `rk` is the 176-byte expanded key.
    """
    s = np.asarray(bytearray(pt), dtype=np.uint8).copy()
    rk = np.asarray(rk, dtype=np.uint8)
    fr, fb, fv = (fault if fault is not None else (0, 0, 0))
    _add_round_key(s, rk, 0)
    for r in range(1, 11):
        if r == fr and fv != 0:
            s[fb] ^= fv  # single-byte fault before SubBytes of round r
        _sub_bytes(s)
        _shift_rows(s)
        if r != 10:
            _mix_columns(s)
        _add_round_key(s, rk, 16 * r)
    return s


def encrypt_block(key, pt, fault=None):
    """Convenience: expand key and encrypt one block."""
    return encrypt(expand_key(key), pt, fault=fault)


def inv_key_schedule_master_from_last(rk_last):
    """Recover the 16-byte master key from the last round key K10.

    Inverts the AES-128 key schedule (FIPS 197 / [S2] Remark 1). `rk_last` is
    the 16 bytes of round key 10.
    """
    rk = np.zeros(176, dtype=np.uint8)
    rk[160:176] = np.asarray(rk_last, dtype=np.uint8)
    # rcon for round i (i=1..10); rcon[10] is the last used in forward expansion
    rcon = [0] * 11
    rc = 1
    for i in range(1, 11):
        rcon[i] = rc
        rc = _xtime(rc)
    # walk words backwards: word index w = 4..43
    for i in range(172, 12, -4):  # fill rk[i-16:i-12] = word (i-16)/4
        w_cur = rk[i:i + 4].astype(np.uint8)
        w_prev = rk[i - 4:i].astype(np.uint8)
        src = i - 16
        if (i // 4) % 4 == 0:  # this word used g()
            round_no = (i // 16)
            t = np.array([SBOX[w_prev[1]] ^ rcon[round_no], SBOX[w_prev[2]],
                          SBOX[w_prev[3]], SBOX[w_prev[0]]], dtype=np.uint8)
            rk[src:src + 4] = w_cur ^ t
        else:
            rk[src:src + 4] = w_cur ^ w_prev
    return rk[:16].copy()
