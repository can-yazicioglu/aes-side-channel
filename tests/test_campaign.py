"""Phase 2: campaign runner oracles.
- a crashed-then-resumed run produces the same final log as an uninterrupted run;
- an independent recount of the raw log agrees with the CSV outcome map;
- the runner's classification matches an independent reclassification;
- faults and resets appear only where the model documents them."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest

from sca.campaign import (SimulatedBackend, HardwareBackend, build_grid,
                          run_campaign, read_log)
from sca.outcome_map import write_csv
from sca.target_model import DEFAULT, fault_round
from experiments.recount_campaign import recount, counts_from_csv

KEY = bytes.fromhex("00112233445566778899aabbccddeeff")
PT = bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")
SEED = 123


def _small_points():
    return build_grid({"offset": range(0, 40, 4), "width": range(0, 40, 3)})


def _strip_time(recs):
    return [{k: v for k, v in r.items() if k != "time"} for r in recs]


def test_build_grid_cartesian():
    pts = build_grid({"a": [1, 2], "b": [3, 4, 5]})
    assert len(pts) == 6
    assert {"a": 1, "b": 3} in pts and {"a": 2, "b": 5} in pts


def test_resume_equals_uninterrupted(tmp_path):
    points, attempts = _small_points(), 4
    backend = SimulatedBackend(KEY, PT, seed=SEED)

    full = tmp_path / "full.jsonl"
    run_campaign(backend, points, attempts, full, seed=SEED)
    full_recs = read_log(full)

    # simulate a crash: keep only the first K lines, then resume
    k = len(full_recs) // 3
    crashed = tmp_path / "crashed.jsonl"
    crashed.write_text("".join(full.read_text().splitlines(keepends=True)[:k]))
    run_campaign(backend, points, attempts, crashed, seed=SEED, resume=True)
    resumed_recs = read_log(crashed)

    assert _strip_time(resumed_recs) == _strip_time(full_recs)


def test_recount_matches_csv(tmp_path):
    points, attempts = _small_points(), 4
    backend = SimulatedBackend(KEY, PT, seed=SEED)
    log = tmp_path / "log.jsonl"
    run_campaign(backend, points, attempts, log, seed=SEED)
    csv_path = tmp_path / "map.csv"
    write_csv(log, csv_path)

    tally, total = recount(log)
    csv_counts = counts_from_csv(csv_path)
    assert set(tally) == set(csv_counts)
    for pk in tally:
        for outcome, n in tally[pk].items():
            assert csv_counts[pk].get(outcome, 0) == n
    assert total == len(points) * attempts


def test_classification_is_consistent(tmp_path):
    """Reclassify each record independently from its ciphertext vs the clean
    reference; it must match the logged outcome."""
    points, attempts = _small_points(), 4
    backend = SimulatedBackend(KEY, PT, seed=SEED)
    log = tmp_path / "log.jsonl"
    run_campaign(backend, points, attempts, log, seed=SEED)
    ref = backend.correct_ciphertext().hex()
    for r in read_log(log):
        ct = r["ciphertext"]
        if r["outcome"] in ("reset", "timeout"):
            assert ct is None
        elif r["outcome"] == "normal":
            assert ct == ref
        elif r["outcome"] == "fault":
            assert ct is not None and ct != ref


def test_fault_and_reset_regions_match_model(tmp_path):
    points = build_grid({"offset": range(0, 40, 2), "width": range(0, 40, 2)})
    backend = SimulatedBackend(KEY, PT, seed=SEED)
    log = tmp_path / "log.jsonl"
    run_campaign(backend, points, 6, log, seed=SEED)
    for r in read_log(log):
        w = r["point"]["width"]
        if r["outcome"] == "fault":
            assert DEFAULT.WIDTH_MIN <= w <= DEFAULT.WIDTH_MAX, f"fault at width {w}"
        if r["outcome"] == "reset":
            assert w > DEFAULT.WIDTH_MAX, f"reset at width {w}"


def test_round9_band_yields_four_byte_diagonal_faults(tmp_path):
    """Faults in the documented round-9 offset band (32..35) are single-byte
    faults before the last MixColumns: exactly 4 ciphertext bytes differ."""
    points = build_grid({"offset": range(32, 36), "width": [18]})
    backend = SimulatedBackend(KEY, PT, seed=SEED)
    log = tmp_path / "log.jsonl"
    run_campaign(backend, points, 20, log, seed=SEED)
    ref = backend.correct_ciphertext()
    faults = [r for r in read_log(log) if r["outcome"] == "fault"]
    assert faults, "expected some faults in the round-9 band"
    for r in faults:
        assert fault_round(r["point"]["offset"]) == 9
        bad = bytes.fromhex(r["ciphertext"])
        ndiff = sum(a != b for a, b in zip(ref, bad))
        assert ndiff == 4, f"round-9 fault changed {ndiff} bytes, expected 4"


def test_hardware_backend_is_a_stub():
    hw = HardwareBackend()
    with pytest.raises(NotImplementedError):
        hw.correct_ciphertext()
    with pytest.raises(NotImplementedError):
        hw.response({"offset": 0, "width": 0}, 0)
