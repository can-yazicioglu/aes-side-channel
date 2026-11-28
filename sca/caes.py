"""Load the C AES (with the fault hook) as a shared library via ctypes.

The campaign and the end-to-end attack drive *the real C firmware code*, not a
Python re-implementation. The shared library is built on demand with
-DAES_FAULT from firmware/aes_masked.c; the normal firmware builds never use
that macro and are unchanged (proved in docs/VERIFICATION.md).
"""
import ctypes
import hashlib
import pathlib
import subprocess

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SRC = _ROOT / "firmware" / "aes_masked.c"
_HDR = _ROOT / "firmware" / "aes_masked.h"
_LIB = _ROOT / "build" / "libaesfault.so"

_lib = None


def _needs_build():
    if not _LIB.exists():
        return True
    lib_mtime = _LIB.stat().st_mtime
    return any(p.stat().st_mtime > lib_mtime for p in (_SRC, _HDR))


def build_lib(cc="gcc"):
    """Compile build/libaesfault.so from the firmware with -DAES_FAULT."""
    _LIB.parent.mkdir(exist_ok=True)
    cmd = [cc, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
           "-DAES_FAULT", "-fPIC", "-shared", str(_SRC), "-o", str(_LIB)]
    subprocess.run(cmd, check=True, cwd=str(_ROOT))
    return _LIB


def _load():
    global _lib
    if _lib is not None:
        return _lib
    if _needs_build():
        build_lib()
    lib = ctypes.CDLL(str(_LIB))
    lib.aes128_expand_key.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    lib.aes128_encrypt.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    lib.aes128_encrypt_fault.argtypes = [ctypes.c_char_p, ctypes.c_char_p,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_ubyte]
    lib.aes128_encrypt_redundant.argtypes = [ctypes.c_char_p, ctypes.c_char_p,
                                             ctypes.c_int, ctypes.c_int, ctypes.c_ubyte, ctypes.c_int]
    _lib = lib
    return lib


def expand_key(key):
    lib = _load()
    rk = ctypes.create_string_buffer(176)
    lib.aes128_expand_key(bytes(key), rk)
    return bytes(rk.raw[:176])


def encrypt(rk, pt):
    lib = _load()
    buf = ctypes.create_string_buffer(bytes(pt), 16)
    lib.aes128_encrypt(bytes(rk), buf)
    return bytes(buf.raw[:16])


def encrypt_fault(rk, pt, fround, fbyte, fval):
    """C firmware encryption with a single-byte fault. fval==0 means no fault."""
    lib = _load()
    buf = ctypes.create_string_buffer(bytes(pt), 16)
    lib.aes128_encrypt_fault(bytes(rk), buf, int(fround), int(fbyte), int(fval) & 0xFF)
    return bytes(buf.raw[:16])


def encrypt_redundant(rk, pt, fround, fbyte, fval, fault_both=False):
    """Redundancy-protected encryption. Returns the ciphertext, or all-zero when
    the fault is caught (output suppressed)."""
    lib = _load()
    buf = ctypes.create_string_buffer(bytes(pt), 16)
    lib.aes128_encrypt_redundant(bytes(rk), buf, int(fround), int(fbyte),
                                 int(fval) & 0xFF, 1 if fault_both else 0)
    return bytes(buf.raw[:16])


def encrypt_block(key, pt, fault=None):
    """Convenience: expand key and encrypt one block, optional fault=(r,b,v)."""
    rk = expand_key(key)
    if fault is None:
        return encrypt(rk, pt)
    return encrypt_fault(rk, pt, *fault)


def lib_fingerprint():
    """SHA-256 of the built shared library, for the reproducibility log."""
    return hashlib.sha256(_LIB.read_bytes()).hexdigest() if _LIB.exists() else None
