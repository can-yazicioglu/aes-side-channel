"""A documented *model* of a fault-injection target. No chip is involved.

A real bench fires a glitch described by (offset, width) and the target then
either runs normally, produces a faulty result, or crashes (reset). This model
reproduces that behaviour as a pure function of (offset, width, seed, attempt),
so a campaign over it is fully reproducible.

The model is intermittent on purpose (a glitch setting works only some of the
time), like real hardware, but deterministic given the seed.

Documented behaviour (all constants in `ModelParams`):

  offset  -> WHICH round the glitch disturbs:  round = 1 + offset // OFFSET_DIV
            (offset 32..35 -> round 9, the single-byte-before-last-MixColumns
             fault the DFA needs; 36..39 -> round 10; etc.)
  width   -> glitch strength:
            width <  WIDTH_MIN            : too weak  -> always NORMAL
            WIDTH_MIN..WIDTH_MAX          : effective -> FAULT with prob p(width),
                                            otherwise NORMAL (the glitch missed)
            width >  WIDTH_MAX            : too strong -> RESET with prob P_RESET,
                                            otherwise NORMAL
  a small P_TIMEOUT models a lost response anywhere on the grid.

A FAULT is a single-byte state fault in the offset-selected round, at a byte
position and value drawn reproducibly from the per-attempt RNG. The faulty
ciphertext is produced by the real C firmware fault hook (sca.caes), not by a
Python re-implementation.
"""
from dataclasses import dataclass
import numpy as np

from . import caes


@dataclass(frozen=True)
class ModelParams:
    OFFSET_DIV: int = 4        # rounds per 4 offset units; offset 32..35 -> round 9
    WIDTH_MIN: int = 10        # below this the glitch is too weak
    WIDTH_MAX: int = 27        # above this the glitch resets the target
    WIDTH_PEAK: float = 18.0   # width with the highest fault probability
    WIDTH_SIGMA: float = 6.0   # spread of the fault-probability bump
    P_FAULT_PEAK: float = 0.70 # peak single-attempt fault probability
    P_RESET: float = 0.90      # reset probability above WIDTH_MAX
    P_TIMEOUT: float = 0.01    # lost-response probability anywhere


DEFAULT = ModelParams()


def fault_round(offset, p: ModelParams = DEFAULT):
    """Round disturbed by a glitch at this offset (1..10)."""
    return min(10, 1 + int(offset) // p.OFFSET_DIV)


def _fault_prob(width, p: ModelParams = DEFAULT):
    if not (p.WIDTH_MIN <= width <= p.WIDTH_MAX):
        return 0.0
    return p.P_FAULT_PEAK * float(np.exp(-((width - p.WIDTH_PEAK) / p.WIDTH_SIGMA) ** 2))


class SimTarget:
    """Simulated AES target with a fixed secret key and plaintext.

    `response(point, attempt, seed)` returns (response_bytes_or_None, timed_out),
    exactly what a bench observes. It never reveals the secret fault parameters;
    the campaign runner classifies the response by comparing to a clean run.
    """

    def __init__(self, key, plaintext, params: ModelParams = DEFAULT):
        self.key = bytes(key)
        self.pt = bytes(plaintext)
        self.params = params
        self.rk = caes.expand_key(self.key)
        self._correct = caes.encrypt(self.rk, self.pt)

    def correct_ciphertext(self):
        """A clean (un-glitched) encryption. A real attacker gets this too."""
        return self._correct

    def response(self, point, attempt, seed):
        p = self.params
        offset = int(point["offset"])
        width = int(point["width"])
        rng = np.random.default_rng([int(seed), offset, width, int(attempt)])
        if rng.random() < p.P_TIMEOUT:
            return None, True  # lost response
        if width < p.WIDTH_MIN:
            return self._correct, False
        if width > p.WIDTH_MAX:
            if rng.random() < p.P_RESET:
                return None, False  # crash / reset
            return self._correct, False
        # effective band: maybe a fault, else the glitch missed
        if rng.random() < _fault_prob(width, p):
            fbyte = int(rng.integers(0, 16))
            fval = int(rng.integers(1, 256))
            fr = fault_round(offset, p)
            ct = caes.encrypt_fault(self.rk, self.pt, fr, fbyte, fval)
            return ct, False
        return self._correct, False

    def ground_truth_fault_round(self, offset):
        """Documented round faulted at an offset (for validating the model only)."""
        return fault_round(offset, self.params)
