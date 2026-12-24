#include "mw.h"
#include <string.h>

int mw_pack(uint8_t out[WIRE_MAX], const uint8_t id[16], const uint8_t sender[8],
            const uint8_t room[8], unsigned ttl, const uint8_t *text, size_t len) {
    if (!len || len>TEXT_MAX || ttl>7) return -1;
    out[0]=1; out[1]=2; out[2]=0; out[3]=(uint8_t)ttl;
    memcpy(out+4,id,16);
    memcpy(out+20,sender,8);
    memcpy(out+28,room,8);
    out[36]=0; out[37]=1;
    out[38]=(uint8_t)(len>>8); out[39]=(uint8_t)len;
    memcpy(out+HEADER,text,len);
    return (int)(HEADER+len);
}

int mw_receive(mw_cache *cache, uint8_t *p, size_t len) {
    if (len<=HEADER || len>WIRE_MAX || p[0]!=1 || p[1]!=2 || p[2] ||
        p[3]>7 || p[36]!=0 || p[37]!=1 ||
        len-HEADER != (size_t)(p[38]*256+p[39])) return -1;
    for (unsigned i=0;i<cache->count;i++)
        if (!memcmp(cache->ids[i],p+4,16)) return 0;
    memcpy(cache->ids[cache->next],p+4,16);
    cache->next=(cache->next+1)%CACHE;
    if (cache->count<CACHE) cache->count++;
    if (!p[3]) return 1;
    p[3]--;
    return 2;
}
