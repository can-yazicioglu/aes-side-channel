#ifndef AES_MASKED_H
#define AES_MASKED_H
#include <stdint.h>
void aes128_expand_key(const uint8_t key[16], uint8_t rk[176]);
void aes128_encrypt(const uint8_t rk[176], uint8_t block[16]);
void aes128_encrypt_masked(const uint8_t rk[176], uint8_t block[16], uint8_t m_in, uint8_t m_out);
#endif
