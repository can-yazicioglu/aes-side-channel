"""Measure how many faulty ciphertexts the DFA needs for the full AES-128 key.

For each of SEEDS x KEYS random (key, plaintext) pairs, feed a stream of random
single-byte round-9 faults until the whole key is recovered, and record the
count. Also verifies the recovered key equals the known key every time.

Writes experiments/dfa_fault_counts.json (the numbers the README cites) and
prints a comparison with the source predictions. All simulated.

Usage: python experiments/dfa_fault_counts.py [--seeds 20] [--keys 100]
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np

from sca import caes, dfa

OUT = pathlib.Path(__file__).resolve().parent / "dfa_fault_counts.json"


def measure(seeds, keys, cap=1000):
    counts = []
    failures = 0
    mismatches = 0
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        for _ in range(keys):
            key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
            pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
            rk = caes.expand_key(key)
            correct = caes.encrypt(rk, pt)
            stream = (caes.encrypt_fault(rk, pt, 9, int(rng.integers(0, 16)),
                                         int(rng.integers(1, 256))) for _ in range(cap))
            n, master = dfa.solve_stream(correct, stream)
            if n is None:
                failures += 1
                continue
            if master != key:
                mismatches += 1
            counts.append(n)
    return counts, failures, mismatches


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--keys", type=int, default=100)
    a = ap.parse_args(argv)

    counts, failures, mismatches = measure(a.seeds, a.keys)
    assert failures == 0, f"{failures} trials never recovered the key within the cap"
    assert mismatches == 0, f"{mismatches} trials recovered the WRONG key"
    c = np.array(counts)
    result = {
        "model": "single-byte fault before the last MixColumns (round 9), unknown position",
        "trials": int(c.size),
        "seeds": a.seeds,
        "keys_per_seed": a.keys,
        "faults_for_full_key": {
            "median": int(np.median(c)),
            "mean": round(float(c.mean()), 2),
            "min": int(c.min()),
            "p25": int(np.percentile(c, 25)),
            "p75": int(np.percentile(c, 75)),
            "p90": int(np.percentile(c, 90)),
            "max": int(c.max()),
        },
        "source_comparison": {
            "Dusart_et_al_[S2]_full_key_bound": "< 50 faulty ciphertexts",
            "Piret_Quisquater_[S1]_stronger_round8_model": "2 faulty ciphertexts",
        },
        "every_trial_recovered_correct_key": True,
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    f = result["faults_for_full_key"]
    print(f"trials={result['trials']}  median={f['median']}  IQR={f['p25']}-{f['p75']}  "
          f"min={f['min']}  p90={f['p90']}  max={f['max']}")
    print(f"all {result['trials']} trials recovered the correct key")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
