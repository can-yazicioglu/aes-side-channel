"""TVLA fixed-vs-random leakage assessment on the simulated traces.

Runs the Welch t-test for the unmasked and masked implementations, first and
second order, and writes experiments/tvla_results.json. The second-order test
uses the centred product of the mask and masked-value samples (the attack aimed
at the masking). All simulated.

Usage: python experiments/run_tvla.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sca.tvla import tvla, THRESHOLD

OUT = pathlib.Path(__file__).resolve().parent / "tvla_results.json"
KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")


def main(n=20000, sigma=1.0, seed=1):
    rows = []
    for kind in ("unmasked", "masked"):
        for order in (1, 2):
            rows.append(tvla(kind, order, KEY, n=n, sigma=sigma, seed=seed))
    OUT.write_text(json.dumps({"threshold": THRESHOLD, "results": rows}, indent=2) + "\n")

    print(f"TVLA fixed-vs-random, n={n}, sigma={sigma}, threshold |t|>{THRESHOLD}")
    print(f"{'impl':9} {'order':5} {'max|t| (two sets)':20} leak?")
    for r in rows:
        print(f"{r['kind']:9} {r['order']:<5} {str(r['max_abs_t']):20} "
              f"{'LEAK' if r['leak_detected'] else 'no'}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
