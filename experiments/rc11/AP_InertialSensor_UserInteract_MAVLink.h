#ifndef __AP_INERTIAL_SENSOR_USER_INTERACT_MAVLINK_H__
#define __AP_INERTIAL_SENSOR_USER_INTERACT_MAVLINK_H__

#include <AP_HAL.h>
#include <GCS_MAVLink.h>
#include "AP_InertialSensor_UserInteract.h"

// Cooperative bridge for the existing six-position solver. One bench session.
class AP_InertialSensor_UserInteract_MAVLink : public AP_InertialSensor_UserInteract {
public:
    AP_InertialSensor_UserInteract_MAVLink(mavlink_channel_t chan,
                                         uint8_t sys=255, uint8_t comp=190) :
        _chan(chan), _sys(sys), _comp(comp), _position(0), _confirmed(false) {
        _active = this;
    }
    ~AP_InertialSensor_UserInteract_MAVLink() { _active = NULL; }
    bool blocking_read();
    void _printf_P(const prog_char *, ...);
    static void handle_message(mavlink_channel_t chan, const mavlink_message_t *msg);
private:
    static AP_InertialSensor_UserInteract_MAVLink *_active;
    mavlink_channel_t _chan;
    uint8_t _sys, _comp, _position;
    bool _confirmed;
};
#endif
