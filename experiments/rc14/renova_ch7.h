#ifndef RENOVA_CH7_H
#define RENOVA_CH7_H
#include <stdint.h>

// Pure state machine used by both AVR code and host tests.
// Invalid or stale input destroys the baseline, not an emergency lockout.
enum RenovaCh7Action { R7_NONE, R7_ARM, R7_DISARM };
struct RenovaCh7 {
    uint32_t since, valid_since;
    uint8_t candidate, stable;
    bool valid_seen;
    RenovaCh7() : since(0), valid_since(0), candidate(0), stable(0), valid_seen(false) {}
    void reset() { candidate=stable=0; valid_seen=false; }
    static uint8_t position(uint16_t pwm, uint16_t low=1200, uint16_t amin=1400, uint16_t amax=1600, uint16_t cut=1800) {
        if (pwm>=900 && pwm<=low) return 1;
        if (pwm>=amin && pwm<=amax) return 2;
        if (pwm>=cut && pwm<=2100) return 3;
        return 0;
    }
    RenovaCh7Action update(uint32_t now, uint16_t pwm, bool valid, bool armed, uint16_t low=1200, uint16_t amin=1400, uint16_t amax=1600, uint16_t cut=1800, uint16_t delay_ms=1000) {
        uint8_t p=position(pwm,low,amin,amax,cut);
        if (!valid) { reset(); return R7_NONE; }
        if (p==3) { reset(); return armed ? R7_DISARM : R7_NONE; }
        if (!valid_seen) { valid_seen=true; valid_since=now; }
        // Require a stable reception window after boot or observed link loss.
        if ((uint32_t)(now-valid_since)<2000) return R7_NONE;
        // Transition gaps cancel debounce, but do not destroy the baseline.
        if (!p) { candidate=0; return R7_NONE; }
        if (p!=candidate) { candidate=p; since=now; return R7_NONE; }
        const uint16_t dwell=p==2?delay_ms:300;
        if (p==stable || (uint32_t)(now-since)<dwell) return R7_NONE;
        uint8_t previous=stable;
        stable=p;
        if (!previous) return R7_NONE; // startup/reconnect: observe only
        if (!armed && p==2 && previous==1) return R7_ARM;
        return R7_NONE;
    }
};
#endif
