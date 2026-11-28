"""Regenerate the fault-injection results and fail if any README number differs.

Backs docs/CLAIMS.md. Re-runs the DFA fault-count measurement and the end-to-end
attack, and compares against the exact numbers quoted in README.md. Exits
non-zero on any mismatch. All simulated.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from experiments.dfa_fault_counts import measure
from experiments import fault_end_to_end as e2e

# The numbers as quoted in README.md (the source of truth for this check).
README = {
    "trials": 2000,
    "median": 13,
    "p25": 11,
    "p75": 17,
    "max": 39,
    "all_correct": True,
}


def main():
    import numpy as np

    failures = []

    # Claim 4-7: DFA fault counts (20 seeds x 100 keys), regenerated.
    counts, fails, mism = measure(20, 100)
    c = np.array(counts)
    got = {
        "trials": int(c.size),
        "median": int(np.median(c)),
        "p25": int(np.percentile(c, 25)),
        "p75": int(np.percentile(c, 75)),
        "max": int(c.max()),
        "all_correct": (fails == 0 and mism == 0),
    }
    for k, v in README.items():
        if got[k] != v:
            failures.append(f"README {k}={v} but regenerated {k}={got[k]}")
    print("DFA fault counts:", got)

    # Claim 13: end-to-end attack recovers the key.
    r = e2e.run()
    if not r["success"]:
        failures.append(f"end-to-end attack failed: {r}")
    print("end-to-end:", "recovered" if r["success"] else "FAILED",
          f"with {r['faults_used']} faults")

    if failures:
        print("\nCLAIMS CHECK FAILED:")
        for f in failures:
            print("  -", f)
        return 1
    print("\nall README fault-injection numbers reproduce exactly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
