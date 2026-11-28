"""Phase 3: differential fault analysis.
- the DFA recovers the master key for many random keys;
- faults needed match the source's order of magnitude;
- sanity checks that MUST fail: wrong round, no fault, wrong MixColumns model.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np

from sca import caes, dfa
from sca.aes_fault import gmul

RNG_KEYS = 12  # random keys exercised in the recovery test


def _round9_faults(rk, pt, rng, n):
    return [caes.encrypt_fault(rk, pt, 9, int(rng.integers(0, 16)), int(rng.integers(1, 256)))
            for _ in range(n)]


def test_dfa_recovers_master_key_many_keys():
    rng = np.random.default_rng(10)
    for _ in range(RNG_KEYS):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        rk = caes.expand_key(key)
        correct = caes.encrypt(rk, pt)
        faults = _round9_faults(rk, pt, rng, 100)  # well above the median need
        master, info = dfa.recover_master_key(correct, faults)
        assert master == key, info


def test_recovered_last_round_key_inverts_to_master():
    rng = np.random.default_rng(11)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    correct = caes.encrypt(rk, pt)
    k10, _ = dfa.recover_last_round_key(correct, _round9_faults(rk, pt, rng, 100))
    assert k10 == bytes(rk[160:176])


def test_fault_count_matches_source_order_of_magnitude():
    """Median full-key faults is well under Dusart's < 50 bound, and clearly
    more than Piret-Quisquater's 2 (we use the weaker round-9 model)."""
    rng = np.random.default_rng(12)
    counts = []
    for _ in range(40):
        key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
        rk = caes.expand_key(key)
        correct = caes.encrypt(rk, pt)
        stream = (caes.encrypt_fault(rk, pt, 9, int(rng.integers(0, 16)), int(rng.integers(1, 256)))
                  for _ in range(500))
        counts.append(dfa.faults_needed(correct, stream))
    assert all(c is not None for c in counts)
    med = float(np.median(counts))
    assert 2 < med < 50, f"median {med} outside the expected (2, 50) range"


# --- sanity checks that MUST fail ---------------------------------------- #

def test_wrong_round_fault_does_not_recover_key():
    """Faults in the wrong round don't give the clean 4-byte diagonal, so the
    DFA must not return the correct key."""
    rng = np.random.default_rng(13)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    correct = caes.encrypt(rk, pt)
    for bad_round in (8, 10):
        faults = [caes.encrypt_fault(rk, pt, bad_round, int(rng.integers(0, 16)),
                                     int(rng.integers(1, 256))) for _ in range(60)]
        master, _ = dfa.recover_master_key(correct, faults)
        assert master != key, f"round {bad_round} faults should not recover the key"


def test_round10_fault_is_single_byte_and_rejected():
    rng = np.random.default_rng(14)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    correct = caes.encrypt(rk, pt)
    faulty = caes.encrypt_fault(rk, pt, 10, 0, 0x11)
    assert sum(a != b for a, b in zip(correct, faulty)) == 1  # no MixColumns after
    col, quads = dfa.candidates_from_fault(correct, faulty)
    assert col is None and quads is None


def test_no_fault_pair_gives_no_constraints():
    rng = np.random.default_rng(15)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    correct = caes.encrypt(rk, pt)
    col, quads = dfa.candidates_from_fault(correct, correct)  # identical -> no fault
    assert col is None and quads is None
    master, _ = dfa.recover_master_key(correct, [correct] * 20)
    assert master is None


def test_planted_wrong_mixcolumns_coefficient_breaks_recovery(monkeypatch):
    """A deliberately wrong MixColumns coefficient in the analysis must make the
    attack fail. Here the top-left coefficient 2 is replaced by 4."""
    rng = np.random.default_rng(16)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    correct = caes.encrypt(rk, pt)
    faults = _round9_faults(rk, pt, rng, 100)

    # confirm the correct table recovers the key
    good, _ = dfa.recover_master_key(correct, faults)
    assert good == key

    # wrong MixColumns matrix (M[0][0]: 2 -> 4)
    M = [[4, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]]
    wrong = [[tuple(gmul(M[r][rin], d) for r in range(4)) for d in range(256)] for rin in range(4)]
    monkeypatch.setattr(dfa, "OUTDIFF", wrong)
    bad, _ = dfa.recover_master_key(correct, faults)
    assert bad != key, "a wrong MixColumns coefficient must not recover the key"
