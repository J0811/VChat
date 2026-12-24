#ifndef MW_H
#define MW_H
#include <stdint.h>
#include <stddef.h>
enum { HEADER=40, TEXT_MAX=512, WIRE_MAX=552, CACHE=256 };
typedef struct { uint8_t ids[CACHE][16]; unsigned count, next; } mw_cache;
int mw_pack(uint8_t out[WIRE_MAX], const uint8_t id[16], const uint8_t sender[8],
            const uint8_t room[8], unsigned ttl, const uint8_t *text, size_t len);
/* -1 invalid, 0 duplicate, 1 deliver only, 2 deliver and forward modified packet */
int mw_receive(mw_cache *cache, uint8_t *packet, size_t len);
#endif
