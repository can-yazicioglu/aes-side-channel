"""Generic fault-injection campaign runner (simulated backend).

Mirrors how a real bench campaign is built (e.g. ChipWhisperer's
GlitchController, [S5]): sweep named parameter axes, and for each point and
attempt arm/trigger/run and classify the outcome as normal / fault / reset /
timeout, logging one JSON line per attempt so a crashed run can resume. The
backend is swappable; the simulated backend is implemented, the hardware backend
is a clearly-marked stub.
"""
import abc
import itertools
import json
import pathlib
import time

from .target_model import SimTarget, DEFAULT

OUTCOMES = ("normal", "fault", "reset", "timeout")


# --------------------------------------------------------------------------- #
# Backend interface                                                           #
# --------------------------------------------------------------------------- #
class Backend(abc.ABC):
    """A campaign backend turns a glitch point + attempt into a raw response."""

    @abc.abstractmethod
    def correct_ciphertext(self) -> bytes:
        """Clean (un-glitched) ciphertext, the classification reference."""

    @abc.abstractmethod
    def response(self, point: dict, attempt: int):
        """Return (response_bytes_or_None, timed_out: bool)."""


class SimulatedBackend(Backend):
    def __init__(self, key, plaintext, seed=0, params=DEFAULT):
        self.target = SimTarget(key, plaintext, params=params)
        self.seed = int(seed)

    def correct_ciphertext(self):
        return self.target.correct_ciphertext()

    def response(self, point, attempt):
        return self.target.response(point, attempt, self.seed)


class HardwareBackend(Backend):
    """Stub for a real bench (ChipWhisperer etc.). NOT IMPLEMENTED.

    A real implementation would, per attempt: set the glitch parameters, reset
    and re-key the target, arm the scope, send the plaintext, read the response
    (or time out), and return it. Left unimplemented on purpose: this repository
    ships only the simulated campaign. See capture/ for the capture-side sketch.
    """

    def correct_ciphertext(self):
        raise NotImplementedError("HardwareBackend is a stub; no board is driven here.")

    def response(self, point, attempt):
        raise NotImplementedError("HardwareBackend is a stub; no board is driven here.")


# --------------------------------------------------------------------------- #
# Points                                                                       #
# --------------------------------------------------------------------------- #
def build_grid(axes: dict):
    """Cartesian product of named axes -> list of point dicts, in a fixed order.

    build_grid({"offset": range(0,40,2), "width": range(0,40,2)}) yields points
    {"offset":.., "width":..}. Axis order is the dict's insertion order.
    """
    names = list(axes)
    value_lists = [list(axes[n]) for n in names]
    return [dict(zip(names, combo)) for combo in itertools.product(*value_lists)]


def _point_key(point):
    return json.dumps(point, sort_keys=True)


def _classify(response, timed_out, reference):
    if timed_out:
        return "timeout"
    if response is None:
        return "reset"
    if response == reference:
        return "normal"
    return "fault"


def _load_done(log_path):
    done = set()
    p = pathlib.Path(log_path)
    if not p.exists():
        return done
    with p.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            done.add((_point_key(rec["point"]), rec["attempt"]))
    return done


# --------------------------------------------------------------------------- #
# Runner                                                                       #
# --------------------------------------------------------------------------- #
def run_campaign(backend: Backend, points, attempts, log_path, resume=True):
    """Run (or resume) a campaign, appending one JSON line per attempt.

    Returns the number of attempts newly written. Finished (point, attempt)
    pairs already in the log are skipped, so an interrupted run resumes to the
    same final log (the per-record wall-clock `time` aside). The logged `seed`
    is the backend's own seed - the value that actually drove the randomness -
    not a separate argument, so the log always documents how to reproduce it.
    """
    log_path = pathlib.Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    done = _load_done(log_path) if resume else set()
    reference = backend.correct_ciphertext()
    seed = getattr(backend, "seed", None)
    written = 0
    with log_path.open("a") as f:
        for point in points:
            pk = _point_key(point)
            for attempt in range(attempts):
                if (pk, attempt) in done:
                    continue
                t0 = time.time()
                resp, timed_out = backend.response(point, attempt)
                outcome = _classify(resp, timed_out, reference)
                rec = {
                    "point": point,
                    "attempt": attempt,
                    "outcome": outcome,
                    "ciphertext": resp.hex() if resp is not None else None,
                    "seed": seed,
                    "time": round(time.time() - t0, 6),
                }
                f.write(json.dumps(rec) + "\n")
                written += 1
    return written


def read_log(log_path):
    recs = []
    with pathlib.Path(log_path).open() as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs
