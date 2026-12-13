// ReNova bench calibration protocol. No motor, mode or mission commands.
// GPL-3.0-or-later; upstream ArduPilot notices remain in the integrated tree.
#ifndef RENOVA_CALIBRATION_H
#define RENOVA_CALIBRATION_H
#include <stdint.h>
#include <string.h>

// Use wire values: the pinned 2015 dialect predates ACCELCAL_VEHICLE_POS.
#define RENOVA_ACCELCAL_VEHICLE_POS 42429U
static inline bool renova_calibration_command(const uint8_t *payload)
{
    const uint16_t command = (uint16_t)payload[28] | ((uint16_t)payload[29] << 8);
    float p[7];
    memcpy(p, payload, sizeof(p));
    if (command == 241U) {
        uint8_t selected = 0;
        for (uint8_t i=0; i<7; ++i) {
            if (p[i] == 0.0f) continue;
            if ((i==0 || i==2 || i==3 || i==4) && p[i]==1.0f) ++selected;
            else if (i==4 && p[i]==2.0f) ++selected;
            else return false; // Includes non-finite and mixed operations.
        }
        return selected == 1;
    }
    if (command == RENOVA_ACCELCAL_VEHICLE_POS) {
        if (!(p[0]>=1.0f && p[0]<=6.0f) || p[0]!=(uint8_t)p[0]) return false;
        for (uint8_t i=1; i<7; ++i) if (p[i]!=0.0f) return false;
        return true;
    }
    if (command == 242U) {
        if (!(p[0]==2.0f || p[0]==5.0f)) return false;
        for (uint8_t i=1; i<4; ++i) if (!(p[i]>=-4000.0f && p[i]<=4000.0f)) return false;
        return p[4]==0.0f && p[5]==0.0f && p[6]==0.0f;
    }
    return false;
}
#endif
