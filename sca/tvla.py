"""TVLA: fixed-versus-random leakage assessment with Welch's t-test.

The non-specific fixed-vs-random test of Goodwill, Jun, Jaffe & Rohatgi [S6]:
collect traces for a fixed plaintext and for random plaintexts (same key), and
at each sample compute Welch's t-statistic between the two groups. |t| > 4.5 at
any sample is evidence of leakage. The test is run on two independent data sets
and a point counts as leaking only if both sets exceed the threshold there
([S6], and Schneider & Moradi [S7]).

Operates on the same Hamming-weight + Gaussian leakage model as sca/simulate.py,
reusing its primitives (HW, first_round_sbox_out). All simulated.
"""
import numpy as np

from .aes import HW, first_round_sbox_out

THRESHOLD = 4.5


def _unmasked(pts, key, sigma, extra_noise_samples, rng):
    z = first_round_sbox_out(pts, key)
    leak = HW[z].astype(np.float64)
    noise = rng.integers(0, 9, size=(len(pts), extra_noise_samples)).astype(np.float64)
    return np.hstack([leak, noise]) + rng.normal(0, sigma, (len(pts), 16 + extra_noise_samples))


def _masked(pts, key, sigma, rng):
    """Samples 0..15 leak HW(mask_i); 16..31 leak HW(S(p^k)_i ^ mask_i)."""
    z = first_round_sbox_out(pts, key)
    m = rng.integers(0, 256, size=(len(pts), 16), dtype=np.uint8)
    leak = np.hstack([HW[m], HW[z ^ m]]).astype(np.float64)
    return leak + rng.normal(0, sigma, leak.shape)


def welch_t(a, b):
    """Per-sample Welch t-statistic between two groups a, b (each (N, T))."""
    ma, mb = a.mean(0), b.mean(0)
    va, vb = a.var(0, ddof=1), b.var(0, ddof=1)
    na, nb = len(a), len(b)
    return (ma - mb) / np.sqrt(va / na + vb / nb)


def _second_order(traces):
    """Centred-product combination of the mask sample b and masked-value sample
    16+b, per byte; isolates second-order leakage."""
    t = traces - traces.mean(0)
    return np.stack([t[:, b] * t[:, 16 + b] for b in range(16)], axis=1)


def _fixed_random(kind, key, n, sigma, rng, fixed_pt):
    fixed_pts = np.tile(np.frombuffer(fixed_pt, dtype=np.uint8), (n, 1))
    rand_pts = rng.integers(0, 256, size=(n, 16), dtype=np.uint8)
    if kind == "unmasked":
        return _unmasked(fixed_pts, key, sigma, 16, rng), _unmasked(rand_pts, key, sigma, 16, rng)
    return _masked(fixed_pts, key, sigma, rng), _masked(rand_pts, key, sigma, rng)


def tvla(kind, order, key, n=20000, sigma=1.0, seed=0,
         fixed_pt=bytes(range(16))):
    """Run fixed-vs-random TVLA. Returns a dict with max|t| for two independent
    data sets and whether leakage is detected (both sets exceed 4.5 at a common
    sample)."""
    key = np.frombuffer(bytes(key), dtype=np.uint8)
    maxes = []
    exceed_masks = []
    for ds in range(2):
        rng = np.random.default_rng([seed, ds])
        f, r = _fixed_random(kind, key, n, sigma, rng, fixed_pt)
        if order == 2:
            f, r = _second_order(f), _second_order(r)
        t = welch_t(f, r)
        maxes.append(float(np.nanmax(np.abs(t))))
        exceed_masks.append(np.abs(t) > THRESHOLD)
    detected = bool(np.any(exceed_masks[0] & exceed_masks[1]))
    return {"kind": kind, "order": order, "n": n, "sigma": sigma,
            "max_abs_t": [round(m, 2) for m in maxes],
            "leak_detected": detected}
