"""Phase 1 oracle: the C fault hook and the independent Python AES must agree
on the faulty ciphertext for every round and byte position. They share no code,
so agreement is real evidence that both are correct."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from sca import caes
from sca import aes_fault
from sca.aes import SBOX

FIPS_KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
FIPS_PT = bytes.fromhex("3243f6a8885a308d313198a2e0370734")
FIPS_CT = bytes.fromhex("3925841d02dc09fbdc118597196a0b32")


def test_c_normal_matches_fips():
    assert caes.encrypt_block(FIPS_KEY, FIPS_PT) == FIPS_CT


def test_python_normal_matches_fips():
    assert bytes(aes_fault.encrypt_block(FIPS_KEY, FIPS_PT)) == FIPS_CT


def test_c_and_python_agree_no_fault_random():
    rng = np.random.default_rng(0)
    for _ in range(50):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        c = caes.encrypt_block(key, pt)
        p = bytes(aes_fault.encrypt_block(key, pt))
        assert c == p


def test_fault_hook_every_round_and_byte():
    """C hook == Python mirror for every (round 1..10, byte 0..15), random keys."""
    rng = np.random.default_rng(1)
    for trial in range(4):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        for rnd in range(1, 11):
            for byte in range(16):
                val = int(rng.integers(1, 256))
                c = caes.encrypt_block(key, pt, fault=(rnd, byte, val))
                p = bytes(aes_fault.encrypt_block(key, pt, fault=(rnd, byte, val)))
                assert c == p, f"trial {trial} round {rnd} byte {byte} val {val}"


def test_round9_single_byte_fault_touches_four_ct_bytes():
    """A fault before the last MixColumns diffuses to exactly one column -> 4 ct bytes."""
    rng = np.random.default_rng(2)
    for _ in range(30):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        byte = int(rng.integers(0, 16))
        val = int(rng.integers(1, 256))
        good = caes.encrypt_block(key, pt)
        bad = caes.encrypt_block(key, pt, fault=(9, byte, val))
        ndiff = sum(a != b for a, b in zip(good, bad))
        assert ndiff == 4, f"byte {byte} val {val} -> {ndiff} differing bytes"


def test_fault_value_zero_is_no_fault():
    assert caes.encrypt_block(FIPS_KEY, FIPS_PT, fault=(9, 0, 0)) == FIPS_CT


# --- sanity check that MUST fail: a planted wrong S-box breaks the oracle ---

def _encrypt_with_wrong_sbox(key, pt, bad_entry):
    """A deliberately buggy copy of the Python AES with one wrong S-box entry."""
    bad_sbox = np.array(SBOX, dtype=np.uint8).copy()
    bad_sbox[bad_entry] ^= 0x01  # corrupt one entry
    s = bytearray(pt)
    rk = aes_fault.expand_key(key)
    for i in range(16):
        s[i] ^= rk[i]
    for r in range(1, 11):
        for i in range(16):
            s[i] = int(bad_sbox[s[i]])
        arr = np.array(s, dtype=np.uint8)
        aes_fault._shift_rows(arr)
        if r != 10:
            aes_fault._mix_columns(arr)
        s = bytearray(int(x) for x in arr)
        for i in range(16):
            s[i] ^= rk[16 * r + i]
    return bytes(s)


def test_planted_sbox_bug_is_caught():
    """A wrong S-box entry must be detectable. We corrupt the entry that the
    round-1 SubBytes of byte 0 is guaranteed to read (pt[0]^key[0]), so the
    buggy encryption must always differ from the correct C implementation.
    A check that cannot fail proves nothing."""
    rng = np.random.default_rng(7)
    for _ in range(50):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        exercised_entry = pt[0] ^ key[0]  # a definite round-1 S-box input
        good = caes.encrypt_block(key, pt)
        bad = _encrypt_with_wrong_sbox(key, pt, exercised_entry)
        assert good != bad
