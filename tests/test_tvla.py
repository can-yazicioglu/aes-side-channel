"""Phase 5: TVLA fixed-vs-random results match the masking story.
Unmasked leaks at first order; masking stops first-order leakage; the
second-order (centred-product) test breaks the masking. All simulated."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np

from sca.tvla import tvla, welch_t, THRESHOLD

KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")


def test_welch_t_zero_for_identical_distributions():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, (5000, 4))
    b = rng.normal(0, 1, (5000, 4))
    assert np.all(np.abs(welch_t(a, b)) < THRESHOLD)  # same distribution -> no leak


def test_unmasked_leaks_at_first_order():
    r = tvla("unmasked", 1, KEY, n=20000, sigma=1.0, seed=1)
    assert r["leak_detected"]
    assert min(r["max_abs_t"]) > 10  # strong, well above 4.5


def test_masking_stops_first_order_leakage():
    r = tvla("masked", 1, KEY, n=20000, sigma=1.0, seed=1)
    assert not r["leak_detected"]
    assert max(r["max_abs_t"]) < THRESHOLD


def test_second_order_breaks_the_masking():
    r = tvla("masked", 2, KEY, n=20000, sigma=1.0, seed=1)
    assert r["leak_detected"]
    assert min(r["max_abs_t"]) > 10


def test_unmasked_second_order_product_combiner_finds_no_second_share():
    """The unmasked trace has no mask share, so the bivariate second-order
    combiner finds nothing; the unmasked leak is first-order (above)."""
    r = tvla("unmasked", 2, KEY, n=20000, sigma=1.0, seed=1)
    assert not r["leak_detected"]
