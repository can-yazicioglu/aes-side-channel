"""Phase 5: the redundancy countermeasure defeats the single-fault DFA, and the
test documents exactly what it does not cover."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np

from sca import caes, dfa


def _setup(seed=0):
    rng = np.random.default_rng(seed)
    key = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    pt = rng.integers(0, 256, 16, dtype=np.uint8).tobytes()
    rk = caes.expand_key(key)
    return key, pt, rk, caes.encrypt(rk, pt), rng


def test_redundant_normal_operation_is_unchanged():
    key, pt, rk, correct, _ = _setup(1)
    assert caes.encrypt_redundant(rk, pt, 9, 0, 0) == correct  # fval 0 = no fault


def test_countermeasure_defeats_the_dfa():
    """With redundancy, a single fault is caught and the output suppressed, so
    the attacker collects no usable faulty ciphertexts and recovers nothing."""
    key, pt, rk, correct, rng = _setup(2)
    protected_outputs = [caes.encrypt_redundant(rk, pt, 9, int(rng.integers(0, 16)),
                                                int(rng.integers(1, 256)), fault_both=False)
                         for _ in range(100)]
    # every protected output is suppressed and unusable
    assert all(o == bytes(16) for o in protected_outputs)
    usable = [o for o in protected_outputs if dfa.candidates_from_fault(correct, o)[0] is not None]
    assert usable == []
    master, _ = dfa.recover_master_key(correct, protected_outputs)
    assert master is None  # attack fails


def test_same_faults_recover_key_without_the_countermeasure():
    """Contrast: the identical faults DO recover the key on the unprotected target."""
    key, pt, rk, correct, rng = _setup(2)
    faults = [caes.encrypt_fault(rk, pt, 9, int(rng.integers(0, 16)), int(rng.integers(1, 256)))
              for _ in range(100)]
    master, _ = dfa.recover_master_key(correct, faults)
    assert master == key


def test_limitation_identical_fault_in_both_computations_bypasses_it():
    """What the countermeasure does NOT cover: if the same fault hits both
    redundant computations, they agree, the faulty ciphertext leaks, and the DFA
    works again."""
    key, pt, rk, correct, rng = _setup(3)
    leaked = [caes.encrypt_redundant(rk, pt, 9, int(rng.integers(0, 16)),
                                     int(rng.integers(1, 256)), fault_both=True)
              for _ in range(100)]
    usable = [o for o in leaked if dfa.candidates_from_fault(correct, o)[0] is not None]
    assert usable, "identical double faults should leak usable faulty ciphertexts"
    master, _ = dfa.recover_master_key(correct, leaked)
    assert master == key
