"""Run the same CPA on captured traces: python experiments/attack_real.py traces/unmasked_5k.npz
Prints recovered key, per-byte rank of the true key, and traces-to-disclosure."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from sca.cpa import attack_key, key_ranks

d = np.load(sys.argv[1])
pts, tr, key = d["plaintexts"], d["traces"].astype(np.float64), d["key"]
guess, scores = attack_key(pts, tr)
print("recovered:", bytes(guess).hex(), "| true:", bytes(key).hex())
print("ranks of true key bytes:", key_ranks(scores, key).tolist())
for n in [50, 100, 200, 500, 1000, 2000, 5000, 10000]:
    if n > len(pts): break
    _, s = attack_key(pts[:n], tr[:n])
    print(f"N={n:>6}: bytes ranked first = {(key_ranks(s, key) == 0).sum()}/16")
