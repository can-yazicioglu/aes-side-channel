/* Host test: FIPS-197 Appendix B vector, and masked == unmasked for every mask pair. */
#include <stdio.h>
#include <string.h>
#include "aes_masked.h"
int main(void) {
    const uint8_t key[16] = {0x2b,0x7e,0x15,0x16,0x28,0xae,0xd2,0xa6,0xab,0xf7,0x15,0x88,0x09,0xcf,0x4f,0x3c};
    const uint8_t pt[16]  = {0x32,0x43,0xf6,0xa8,0x88,0x5a,0x30,0x8d,0x31,0x31,0x98,0xa2,0xe0,0x37,0x07,0x34};
    const uint8_t ct[16]  = {0x39,0x25,0x84,0x1d,0x02,0xdc,0x09,0xfb,0xdc,0x11,0x85,0x97,0x19,0x6a,0x0b,0x32};
    uint8_t rk[176], b[16];
    aes128_expand_key(key, rk);
    memcpy(b, pt, 16); aes128_encrypt(rk, b);
    if (memcmp(b, ct, 16)) { puts("FAIL unmasked FIPS-197"); return 1; }
    for (int mi = 0; mi < 256; mi++) for (int mo = 0; mo < 256; mo++) {
        memcpy(b, pt, 16); aes128_encrypt_masked(rk, b, (uint8_t)mi, (uint8_t)mo);
        if (memcmp(b, ct, 16)) { printf("FAIL masked m_in=%d m_out=%d\n", mi, mo); return 1; }
    }
    puts("OK: FIPS-197 vector, and all 65,536 mask pairs give the same ciphertext");
    return 0;
}
