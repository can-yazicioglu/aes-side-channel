"""Correlation power analysis (Brier, Clavier, Olivier, CHES 2004)."""
import numpy as np
from .aes import SBOX, HW

def _hyp(pts_byte):
    k = np.arange(256, dtype=np.uint8)
    return HW[SBOX[np.bitwise_xor(pts_byte[:, None], k[None, :])]].astype(np.float64)  # (N,256)

def corr_matrix(h, traces):
    """Pearson correlation between every hypothesis column and every sample: (256, T)."""
    h = h - h.mean(0); t = traces - traces.mean(0)
    num = h.T @ t
    den = np.sqrt((h * h).sum(0))[:, None] * np.sqrt((t * t).sum(0))[None, :]
    return num / np.where(den == 0, 1, den)

def attack_byte(pts, traces, byte):
    """Return (scores per key guess, best sample per guess). Score = max |rho| over samples."""
    r = np.abs(corr_matrix(_hyp(pts[:, byte]), traces))
    return r.max(1), r.argmax(1)

def attack_key(pts, traces):
    scores = np.stack([attack_byte(pts, traces, b)[0] for b in range(16)])  # (16,256)
    return scores.argmax(1).astype(np.uint8), scores

def key_ranks(scores, key):
    """Rank (0 = best) of the true key byte in each byte's score list."""
    return np.array([int((scores[b] > scores[b, key[b]]).sum()) for b in range(16)])

def second_order_preprocess(traces, i, j):
    """Centred product combining of samples i and j (Prouff, Rivain, Bevan 2009)."""
    t = traces - traces.mean(0)
    return (t[:, i] * t[:, j])[:, None]

def attack_masked_key(pts, traces):
    """Second-order CPA assuming known points of interest (mask at b, masked value at 16+b).
    Known POIs is a strong attacker assumption; say so in the write-up."""
    scores = np.zeros((16, 256))
    for b in range(16):
        comb = second_order_preprocess(traces, b, 16 + b)
        scores[b] = np.abs(corr_matrix(_hyp(pts[:, b]), comb))[:, 0]
    return scores.argmax(1).astype(np.uint8), scores
