import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from sca.aes import SBOX
from sca.simulate import unmasked_traces, masked_traces
from sca.cpa import attack_key, attack_masked_key

KEY = np.frombuffer(bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c"), dtype=np.uint8)

def test_sbox_known_values():  # FIPS-197 Figure 7
    assert SBOX[0x00] == 0x63 and SBOX[0x53] == 0xED and SBOX[0xFF] == 0x16
    assert len(set(SBOX.tolist())) == 256

def test_cpa_recovers_key_low_noise():
    pts, tr = unmasked_traces(500, KEY, sigma=1.0, seed=1)
    guess, _ = attack_key(pts, tr)
    assert (guess == KEY).all()

def test_masking_defeats_first_order_cpa():
    pts, tr = masked_traces(5000, KEY, sigma=1.0, seed=2)
    guess, _ = attack_key(pts, tr)
    assert (guess == KEY).sum() <= 2  # chance level is 16/256 bytes

def test_second_order_breaks_masking():
    pts, tr = masked_traces(5000, KEY, sigma=0.5, seed=3)
    guess, _ = attack_masked_key(pts, tr)
    assert (guess == KEY).all()
