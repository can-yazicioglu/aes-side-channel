"""Run a simulated fault-injection campaign and write the outcome map.

Sweeps a 2-D (offset, width) grid against the simulated target, logs one JSON
line per attempt, then writes a CSV outcome map and a PNG heat map. Everything
is simulated; no chip is glitched.

Usage:
  python experiments/run_campaign.py              # defaults, fresh run
  python experiments/run_campaign.py --resume     # continue an interrupted log
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sca.campaign import SimulatedBackend, build_grid, run_campaign
from sca.outcome_map import write_csv, write_heatmap

# Fixed "secret" target key and plaintext for the demo (the attack recovers the
# key from ciphertexts alone; it is known here only to check the result).
DEMO_KEY = bytes.fromhex("00112233445566778899aabbccddeeff")
DEMO_PT = bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")  # NIST SP 800-38A block
OUTDIR = pathlib.Path(__file__).resolve().parent / "campaign"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset-max", type=int, default=40)
    ap.add_argument("--width-max", type=int, default=40)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--attempts", type=int, default=6)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--outdir", default=str(OUTDIR))
    ap.add_argument("--resume", action="store_true", help="continue an existing log")
    a = ap.parse_args(argv)

    outdir = pathlib.Path(a.outdir)
    log = outdir / "log.jsonl"
    csv_path = outdir / "outcome_map.csv"
    png = outdir / "heatmap.png"
    if not a.resume and log.exists():
        log.unlink()

    backend = SimulatedBackend(DEMO_KEY, DEMO_PT, seed=a.seed)
    points = build_grid({"offset": range(0, a.offset_max, a.step),
                         "width": range(0, a.width_max, a.step)})
    n = run_campaign(backend, points, a.attempts, log, seed=a.seed, resume=a.resume)
    write_csv(log, csv_path)
    write_heatmap(log, png, x_axis="offset", y_axis="width")

    # brief summary
    from collections import Counter
    from sca.campaign import read_log
    c = Counter(r["outcome"] for r in read_log(log))
    print(f"wrote {n} new attempts; log={log}")
    print("outcomes: " + ", ".join(f"{k}={c[k]}" for k in ("normal", "fault", "reset", "timeout")))
    print(f"CSV: {csv_path}")
    print(f"heat map: {png}")


if __name__ == "__main__":
    main()
