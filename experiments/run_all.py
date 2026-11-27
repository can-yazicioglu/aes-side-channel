"""Reproduce every number in the README results table.

Metric: traces needed until ALL 16 true key bytes are ranked first, and
stay first for every larger N tested (median over seeds)."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from sca.simulate import unmasked_traces, masked_traces
from sca.cpa import attack_key, attack_masked_key, key_ranks

KEY = np.frombuffer(bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c"), dtype=np.uint8)  # FIPS-197 example key
GRID = [10, 20, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000, 15000, 20000]

def traces_to_disclosure(gen, attack, sigma, seed, nmax):
    pts, tr = gen(nmax, KEY, sigma=sigma, seed=seed)
    ok_from = None
    for n in [g for g in GRID if g <= nmax]:
        _, scores = attack(pts[:n], tr[:n])
        if key_ranks(scores, KEY).max() == 0:
            ok_from = ok_from or n
        else:
            ok_from = None
    return ok_from

def main(seeds=5):
    rows = []
    for sigma in [0.5, 1.0, 2.0, 4.0]:
        u = [traces_to_disclosure(unmasked_traces, attack_key, sigma, s, 5000) for s in range(seeds)]
        f = [traces_to_disclosure(masked_traces, attack_key, sigma, s, 20000) for s in range(seeds)]
        s2 = [traces_to_disclosure(masked_traces, attack_masked_key, sigma, s, 20000) for s in range(seeds)]
        med = lambda xs: None if any(x is None for x in xs) else int(np.median(xs))
        rows.append(dict(sigma=sigma, unmasked_1st_order=med(u), masked_1st_order=med(f), masked_2nd_order=med(s2)))
    print(f"{'sigma':>6} | {'unmasked, CPA':>14} | {'masked, 1st-order CPA':>22} | {'masked, 2nd-order CPA':>22}")
    for r in rows:
        fmt = lambda v: "not broken" if v is None else str(v)
        print(f"{r['sigma']:>6} | {fmt(r['unmasked_1st_order']):>14} | {fmt(r['masked_1st_order']):>22} | {fmt(r['masked_2nd_order']):>22}")
    pathlib.Path(__file__).with_name("results.json").write_text(json.dumps(rows, indent=2))

if __name__ == "__main__":
    main()
