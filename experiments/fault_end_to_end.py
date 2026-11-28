"""End-to-end simulated fault attack on AES-128.

One command: scan the glitch grid, locate the fault region, collect faulty
ciphertexts there, recover the key by DFA and check it against the known key.
Exits non-zero if the recovered key is wrong. Everything is simulated.

Usage: python experiments/fault_end_to_end.py
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from sca.campaign import SimulatedBackend, build_grid
from sca import dfa

KEY = bytes.fromhex("8899aabbccddeeff0011223344556677")
PT = bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")


def run(key=KEY, plaintext=PT, seed=4242, scan_step=4, scan_attempts=4, exploit_attempts=40):
    backend = SimulatedBackend(key, plaintext, seed=seed)
    reference = backend.correct_ciphertext()

    # Step 1: coarse scan to find where faults happen (the attacker does not
    # know which offset corresponds to which round).
    scan_points = build_grid({"offset": range(0, 40, scan_step),
                              "width": range(0, 40, scan_step)})
    fault_points = []
    for p in scan_points:
        for a in range(scan_attempts):
            resp, timed_out = backend.response(p, a)
            if not timed_out and resp is not None and resp != reference:
                fault_points.append(p)
                break

    # Step 2: exploit the fault region - gather faulty ciphertexts, then keep
    # only those the DFA can use (single-byte faults before the last MixColumns,
    # i.e. exactly four differing bytes forming one column).
    faulty = []
    for p in fault_points:
        for a in range(scan_attempts, scan_attempts + exploit_attempts):
            resp, timed_out = backend.response(p, a)
            if not timed_out and resp is not None and resp != reference:
                faulty.append(resp)
    usable = [ct for ct in faulty if dfa.candidates_from_fault(reference, ct)[0] is not None]

    # Step 3: recover the key and check it.
    n_used, master = dfa.solve_stream(reference, usable)
    success = master is not None and master == key
    return {
        "fault_points": len(fault_points),
        "faulty_collected": len(faulty),
        "usable_faults": len(usable),
        "faults_used": n_used,
        "recovered": master.hex() if master else None,
        "known": key.hex(),
        "success": success,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=4242)
    a = ap.parse_args(argv)
    r = run(seed=a.seed)
    print(f"scan found {r['fault_points']} fault points; collected {r['faulty_collected']} "
          f"faulty ciphertexts, {r['usable_faults']} usable (round-9 single-byte).")
    if r["success"]:
        print(f"KEY RECOVERED with {r['faults_used']} faults: {r['recovered']}")
        print(f"matches known key: {r['known']}")
        return 0
    print(f"FAILED to recover the key. recovered={r['recovered']} known={r['known']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
