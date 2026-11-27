"""Capture N traces from a ChipWhisperer-Nano / -Lite into traces/<name>.npz.

UNTESTED until the board arrives: check the API against the docs of the
ChipWhisperer version you install (pip install chipwhisperer).
Usage: python capture/capture.py --n 5000 --cmd p --name unmasked_5k
"""
import argparse, pathlib, numpy as np

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--cmd", choices=["p", "m"], default="p", help="p = unmasked, m = masked")
    ap.add_argument("--name", required=True)
    ap.add_argument("--key", default="2b7e151628aed2a6abf7158809cf4f3c")
    a = ap.parse_args()

    import chipwhisperer as cw
    scope = cw.scope(); scope.default_setup()
    target = cw.target(scope, cw.targets.SimpleSerial2)
    key = bytearray.fromhex(a.key)
    target.simpleserial_write("k", key); target.simpleserial_wait_ack()
    rng = np.random.default_rng()
    pts, trs = [], []
    for _ in range(a.n):
        pt = bytearray(rng.integers(0, 256, 16, dtype=np.uint8).tobytes())
        scope.arm(); target.simpleserial_write(a.cmd, pt)
        if scope.capture(): continue          # timeout: skip, it is counted below
        target.simpleserial_read("r", 16)
        pts.append(list(pt)); trs.append(scope.get_last_trace())
    out = pathlib.Path("traces"); out.mkdir(exist_ok=True)
    np.savez_compressed(out / f"{a.name}.npz", plaintexts=np.array(pts, np.uint8),
                        traces=np.array(trs, np.float32), key=np.frombuffer(key, np.uint8))
    print(f"saved {len(trs)}/{a.n} traces to traces/{a.name}.npz")
    scope.dis(); target.dis()

if __name__ == "__main__":
    main()
