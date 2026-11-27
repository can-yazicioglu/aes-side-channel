"""Simulated power traces with a Hamming-weight leakage model.

This is a stand-in until real traces exist (ChipWhisperer capture, see
capture/). Every assumption is explicit so the README can state the
threat model honestly:
  * leakage = HW(intermediate) + Gaussian noise (sigma), one sample each
  * extra pure-noise samples so the attack must find the right point
  * masked variant: first-order Boolean masking of the S-box output with a
    fresh uniform mask per byte per trace; mask and masked value leak at
    two different samples (the classic second-order setting).
"""
import numpy as np
from .aes import HW, first_round_sbox_out

def unmasked_traces(n, key, sigma=1.0, extra_noise_samples=16, seed=0):
    rng = np.random.default_rng(seed)
    pts = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    z = first_round_sbox_out(pts, key)
    leak = HW[z].astype(np.float64)
    noise_cols = rng.integers(0, 9, size=(n, extra_noise_samples)).astype(np.float64)
    traces = np.hstack([leak, noise_cols]) + rng.normal(0, sigma, (n, 16 + extra_noise_samples))
    return pts, traces  # sample i (i < 16) leaks byte i

def masked_traces(n, key, sigma=1.0, seed=0):
    """Samples 0..15 leak HW(mask_i); samples 16..31 leak HW(S(p^k)_i ^ mask_i)."""
    rng = np.random.default_rng(seed)
    pts = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    z = first_round_sbox_out(pts, key)
    m = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    leak = np.hstack([HW[m], HW[z ^ m]]).astype(np.float64)
    return pts, leak + rng.normal(0, sigma, leak.shape)
