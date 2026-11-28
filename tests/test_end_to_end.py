"""Phase 4: the end-to-end attack recovers the key and the command's exit code
reflects success."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from experiments import fault_end_to_end as e2e
from sca import dfa


def test_end_to_end_recovers_key_multiple_seeds():
    for seed in (4242, 1, 77):
        r = e2e.run(seed=seed)
        assert r["success"], r
        assert r["recovered"] == r["known"]
        assert r["usable_faults"] >= r["faults_used"]


def test_main_returns_zero_on_success():
    assert e2e.main(["--seed", "4242"]) == 0


def test_main_returns_nonzero_on_wrong_key(monkeypatch):
    """If recovery produced the wrong key, the command must exit non-zero."""
    monkeypatch.setattr(dfa, "solve_stream", lambda ref, stream: (5, b"\x00" * 16))
    assert e2e.main(["--seed", "4242"]) == 1
