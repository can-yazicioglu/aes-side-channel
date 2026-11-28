"""Independent recount of a campaign log, as an oracle for the runner.

Reads the raw JSONL log line by line and tallies outcomes per point with a code
path that shares nothing with sca/outcome_map.summarize, then compares to the
CSV outcome map. Exits non-zero on any disagreement.

Usage: python experiments/recount_campaign.py <log.jsonl> <outcome_map.csv>
"""
import csv
import json
import sys
from collections import defaultdict


def recount(log_path):
    """point_key -> {outcome: count}, counted directly from the raw log."""
    tally = defaultdict(lambda: defaultdict(int))
    total = 0
    with open(log_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            pk = json.dumps(rec["point"], sort_keys=True)
            tally[pk][rec["outcome"]] += 1
            total += 1
    return tally, total


def counts_from_csv(csv_path):
    out = {}
    with open(csv_path) as f:
        r = csv.DictReader(f)
        outcome_cols = [c for c in r.fieldnames if c.startswith("n_")]
        axis_cols = [c for c in r.fieldnames if c not in outcome_cols and c not in ("n", "label")]
        for row in r:
            point = {}
            for a in axis_cols:
                val = row[a]
                try:
                    val = int(val)
                except ValueError:
                    pass
                point[a] = val
            pk = json.dumps(point, sort_keys=True)
            out[pk] = {c[2:]: int(row[c]) for c in outcome_cols}
    return out


def main(log_path, csv_path):
    tally, total = recount(log_path)
    csv_counts = counts_from_csv(csv_path)
    if set(tally) != set(csv_counts):
        print(f"MISMATCH: {len(tally)} points in log vs {len(csv_counts)} in CSV")
        return 1
    mism = 0
    for pk in tally:
        for outcome, n in tally[pk].items():
            if csv_counts[pk].get(outcome, 0) != n:
                mism += 1
                print(f"MISMATCH at {pk}: {outcome} log={n} csv={csv_counts[pk].get(outcome, 0)}")
    if mism:
        print(f"{mism} mismatches")
        return 1
    print(f"recount OK: {total} attempts across {len(tally)} points agree with the CSV")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
