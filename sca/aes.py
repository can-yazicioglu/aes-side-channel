"""Minimal AES-128 pieces needed for first-round attacks (and a full
key-schedule check). Pure numpy, no external crypto library."""
import numpy as np

def _build_sbox():
    sbox = np.zeros(256, dtype=np.uint8)
    p = q = 1
    while True:
        # p *= 3 in GF(2^8)
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        # q /= 3
        q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 0xFF
        if q & 0x80: q ^= 0x09
        x = q ^ (((q << 1) | (q >> 7)) & 0xFF) ^ (((q << 2) | (q >> 6)) & 0xFF) \
              ^ (((q << 3) | (q >> 5)) & 0xFF) ^ (((q << 4) | (q >> 4)) & 0xFF)
        sbox[p] = x ^ 0x63
        if p == 1: break
    sbox[0] = 0x63
    return sbox

SBOX = _build_sbox()
HW = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)

def first_round_sbox_out(plaintexts, key):
    """SubBytes output of round 1: S(p XOR k), shape (N, 16)."""
    return SBOX[np.bitwise_xor(plaintexts, np.asarray(key, dtype=np.uint8))]
