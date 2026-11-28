#ifndef AES_MASKED_H
#define AES_MASKED_H
#include <stdint.h>
void aes128_expand_key(const uint8_t key[16], uint8_t rk[176]);
void aes128_encrypt(const uint8_t rk[176], uint8_t block[16]);
void aes128_encrypt_masked(const uint8_t rk[176], uint8_t block[16], uint8_t m_in, uint8_t m_out);

#ifdef AES_FAULT
/* Test-build-only fault hook (compiled only with -DAES_FAULT; the normal
 * builds never see it). Encrypt, but XOR `fval` into state byte `fbyte` at the
 * start of round `fround` (before that round's SubBytes). fround in 1..10,
 * fbyte in 0..15; fround==0 or fval==0 means no fault. For a single-byte fault
 * before the last MixColumns (DFA), use fround==9. */
void aes128_encrypt_fault(const uint8_t rk[176], uint8_t block[16],
                          int fround, int fbyte, uint8_t fval);

/* Redundancy countermeasure: compute the encryption twice and compare; on a
 * mismatch, suppress the output (write all-zero) so no faulty ciphertext leaks.
 * The fault hits the first computation; it hits the second too iff fault_both.
 * Test-build only. */
void aes128_encrypt_redundant(const uint8_t rk[176], uint8_t block[16],
                              int fround, int fbyte, uint8_t fval, int fault_both);
#endif
#endif
