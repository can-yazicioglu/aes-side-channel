/* AES-128 encryption, unmasked and first-order Boolean masked (table
 * recomputation). Portable C99: builds on the host for tests and drops
 * into a ChipWhisperer simpleserial target unchanged.
 *
 * Masking scheme (deliberately simple, a teaching baseline):
 *   - two random bytes per encryption: m_in, m_out
 *   - masked table T[x ^ m_in] = S[x] ^ m_out, rebuilt every encryption
 *   - every state byte carries the SAME mask, which ShiftRows and
 *     MixColumns preserve (2m ^ 3m ^ m ^ m = m in GF(2^8))
 * Known weaknesses to measure, not hide: same mask on all 16 bytes,
 * the table rebuild leaks m_in/m_out over 256 operations (horizontal
 * attacks), and any second-order attack breaks it.
 */
#include "aes_masked.h"

static const uint8_t SBOX[256] = {
0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16};

static uint8_t xt(uint8_t x) { return (uint8_t)((x << 1) ^ ((x >> 7) * 0x1b)); }

void aes128_expand_key(const uint8_t key[16], uint8_t rk[176]) {
    uint8_t rcon = 1;
    for (int i = 0; i < 16; i++) rk[i] = key[i];
    for (int i = 16; i < 176; i += 4) {
        uint8_t t[4] = { rk[i-4], rk[i-3], rk[i-2], rk[i-1] };
        if (i % 16 == 0) {
            uint8_t u = t[0];
            t[0] = SBOX[t[1]] ^ rcon; t[1] = SBOX[t[2]]; t[2] = SBOX[t[3]]; t[3] = SBOX[u];
            rcon = xt(rcon);
        }
        for (int j = 0; j < 4; j++) rk[i+j] = rk[i-16+j] ^ t[j];
    }
}

static void shift_rows(uint8_t s[16]) {
    uint8_t t;
    t = s[1];  s[1] = s[5];  s[5] = s[9];  s[9] = s[13]; s[13] = t;
    t = s[2];  s[2] = s[10]; s[10] = t; t = s[6]; s[6] = s[14]; s[14] = t;
    t = s[3];  s[3] = s[15]; s[15] = s[11]; s[11] = s[7]; s[7] = t;
}

static void mix_columns(uint8_t s[16]) {
    for (int c = 0; c < 16; c += 4) {
        uint8_t a = s[c], b = s[c+1], d = s[c+2], e = s[c+3], all = a ^ b ^ d ^ e;
        s[c]   ^= all ^ xt(a ^ b);
        s[c+1] ^= all ^ xt(b ^ d);
        s[c+2] ^= all ^ xt(d ^ e);
        s[c+3] ^= all ^ xt(e ^ a);
    }
}

static void add_rk(uint8_t s[16], const uint8_t *rk) { for (int i = 0; i < 16; i++) s[i] ^= rk[i]; }

void aes128_encrypt(const uint8_t rk[176], uint8_t s[16]) {
    add_rk(s, rk);
    for (int r = 1; r <= 10; r++) {
        for (int i = 0; i < 16; i++) s[i] = SBOX[s[i]];   /* <- CPA target in round 1 */
        shift_rows(s);
        if (r != 10) mix_columns(s);
        add_rk(s, rk + 16 * r);
    }
}

void aes128_encrypt_masked(const uint8_t rk[176], uint8_t s[16], uint8_t m_in, uint8_t m_out) {
    uint8_t T[256];
    for (int x = 0; x < 256; x++) T[x ^ m_in] = SBOX[x] ^ m_out;   /* table recomputation */
    for (int i = 0; i < 16; i++) s[i] ^= m_in;                       /* mask plaintext */
    add_rk(s, rk);                                                    /* state masked by m_in */
    for (int r = 1; r <= 10; r++) {
        for (int i = 0; i < 16; i++) s[i] = T[s[i]];                 /* now masked by m_out */
        shift_rows(s);
        if (r != 10) mix_columns(s);                                  /* mask m_out preserved */
        add_rk(s, rk + 16 * r);
        if (r != 10) for (int i = 0; i < 16; i++) s[i] ^= m_out ^ m_in; /* remask: never unmasked */
    }
    for (int i = 0; i < 16; i++) s[i] ^= m_out;                      /* unmask ciphertext */
}

#ifdef AES_FAULT
/* Fault hook: unmasked encryption with a single-byte state fault injected at
 * the start of round `fround` (before SubBytes), XORing `fval` into byte
 * `fbyte`. Only compiled into the test/shared build (-DAES_FAULT); the normal
 * object file above is byte-for-byte unchanged because this is not seen without
 * the macro. Mirrors aes128_encrypt exactly apart from the one injection line. */
void aes128_encrypt_fault(const uint8_t rk[176], uint8_t s[16],
                          int fround, int fbyte, uint8_t fval) {
    add_rk(s, rk);
    for (int r = 1; r <= 10; r++) {
        if (r == fround && fval != 0) s[fbyte] ^= fval;   /* single-byte fault, before SubBytes */
        for (int i = 0; i < 16; i++) s[i] = SBOX[s[i]];
        shift_rows(s);
        if (r != 10) mix_columns(s);
        add_rk(s, rk + 16 * r);
    }
}

/* Redundancy countermeasure (compute twice, compare, suppress on mismatch).
 * Models a transient fault that hits one of two redundant computations: the
 * two results then differ and the output is withheld (all-zero), so no faulty
 * ciphertext leaks to a DFA. If fault_both is set, the same fault hits both
 * computations, they agree, and the faulty output is NOT caught: that is the
 * attack the countermeasure does not cover (see docs/COUNTERMEASURE.md). */
void aes128_encrypt_redundant(const uint8_t rk[176], uint8_t s[16],
                              int fround, int fbyte, uint8_t fval, int fault_both) {
    uint8_t a[16], b[16];
    for (int i = 0; i < 16; i++) { a[i] = s[i]; b[i] = s[i]; }
    aes128_encrypt_fault(rk, a, fround, fbyte, fval);
    aes128_encrypt_fault(rk, b, fault_both ? fround : 0, fbyte, fault_both ? fval : 0);
    int mismatch = 0;
    for (int i = 0; i < 16; i++) if (a[i] != b[i]) mismatch = 1;
    if (mismatch) { for (int i = 0; i < 16; i++) s[i] = 0x00; }   /* suppress */
    else          { for (int i = 0; i < 16; i++) s[i] = a[i]; }
}
#endif
