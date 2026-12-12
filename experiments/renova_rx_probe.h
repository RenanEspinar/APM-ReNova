/* ReNova read-only MAVLink2 RX research probe; no flight command dispatch.
 * Reuses caller payload storage. Consumes unsupported complete frames,
 * including signatures, rather than feeding their contents to the v1 parser.
 */
#ifndef RENOVA_RX_PROBE_H
#define RENOVA_RX_PROBE_H
#include <stdint.h>
#include <string.h>
struct RenovaRx {
    uint16_t crc, remaining;
    uint8_t len, pos, flags, seq, sys, comp, id, valid, low;
};
static inline uint16_t renova_rx_crc(uint16_t crc, uint8_t b) {
    uint8_t t=b^(uint8_t)crc;
    t^=(uint8_t)(t<<4);
    return (crc>>8)^((uint16_t)t<<8)^((uint16_t)t<<3)^(t>>4);
}
static inline void renova_rx_start(RenovaRx &s) {
    memset(&s,0,sizeof(s));
    s.crc=0xffff; s.remaining=1; s.valid=1;
}
/* 0: in progress; 1: accepted; 2: discarded. */
static inline uint8_t renova_rx_byte(RenovaRx &s, uint8_t b, uint8_t *payload) {
    if (s.pos<9) {
        s.crc=renova_rx_crc(s.crc,b);
        switch(s.pos++) {
        case 0: s.len=b; s.remaining=(uint16_t)b+11; if(!b || b>20) s.valid=0; break;
        case 1: s.flags=b; if(b&1) s.remaining+=13; if(b) s.valid=0; break;
        case 2: break;
        case 3: s.seq=b; break;
        case 4: s.sys=b; break;
        case 5: s.comp=b; break;
        case 6: s.id=b; if(b!=20 && b!=21) s.valid=0; break;
        case 7: case 8: if(b) s.valid=0; break;
        }
        --s.remaining;
        return 0;
    }
    // Remaining is payload + CRC + optional signature after header.
    uint16_t tail=(s.flags&1)?13:0;
    if(s.remaining>tail+2) {
        uint8_t i=(uint8_t)((uint16_t)s.len-(s.remaining-tail-2));
        s.crc=renova_rx_crc(s.crc,b);
        if(s.valid && i<20) payload[i]=b;
    } else if(s.remaining==tail+2) {
        s.crc=renova_rx_crc(s.crc,s.id==20?214:159);
        s.low=b;
    } else if(s.remaining==tail+1) {
        if(s.low!=(uint8_t)s.crc || b!=(uint8_t)(s.crc>>8)) s.valid=0;
    }
    if(--s.remaining) return 0;
    uint8_t n=s.id==20?20:2;
    if(!s.valid || s.len>n) return 2;
    memset(payload+s.len,0,n-s.len);
    return 1;
}
#endif
