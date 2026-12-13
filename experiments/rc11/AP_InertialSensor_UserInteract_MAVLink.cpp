// Adapted from ArduPilot's AP_InertialSensor_UserInteract_MAVLink.cpp.
// GPL-3.0-or-later. ReNova adds bounded waits and a position handshake.
#include <stdarg.h>
#include <AP_HAL.h>
#include <GCS_MAVLink.h>
#include "AP_InertialSensor_UserInteract_MAVLink.h"
#include <include/mavlink/v1.0/renova_calibration.h>

extern const AP_HAL::HAL& hal;
AP_InertialSensor_UserInteract_MAVLink *AP_InertialSensor_UserInteract_MAVLink::_active;

void AP_InertialSensor_UserInteract_MAVLink::handle_message(
    mavlink_channel_t chan, const mavlink_message_t *msg)
{
    AP_InertialSensor_UserInteract_MAVLink *s = _active;
    if (!s || s->_position==0 || chan!=s->_chan ||
        msg->sysid!=s->_sys || msg->compid!=s->_comp) return;
    if (msg->msgid == MAVLINK_MSG_ID_COMMAND_LONG) {
        mavlink_command_long_t p;
        mavlink_msg_command_long_decode(msg, &p);
        if ((p.target_system!=0 && p.target_system!=mavlink_system.sysid) ||
            (p.target_component!=0 && p.target_component!=mavlink_system.compid)) return;
        if (p.command==RENOVA_ACCELCAL_VEHICLE_POS && p.param1==s->_position &&
            p.param2==0 && p.param3==0 && p.param4==0 && p.param5==0 &&
            p.param6==0 && p.param7==0) s->_confirmed=true;
    } else if (msg->msgid == MAVLINK_MSG_ID_COMMAND_ACK) {
        // Historical MP used command=1,result=position or command=241,result=0.
        // Legacy ACK has no position in the latter form; retain that limitation.
        mavlink_command_ack_t ack;
        mavlink_msg_command_ack_decode(msg, &ack);
        if ((ack.command==1 && ack.result==s->_position) ||
            (ack.command==241 && ack.result==0)) s->_confirmed=true;
    }
}

bool AP_InertialSensor_UserInteract_MAVLink::blocking_read()
{
    ++_position;
    _confirmed=false;
    const uint32_t start=hal.scheduler->millis();
    uint32_t last_prompt=start-1000U;
    while ((uint32_t)(hal.scheduler->millis()-start)<30000U) {
        const uint32_t now=hal.scheduler->millis();
        if ((uint32_t)(now-last_prompt)>=1000U &&
            comm_get_txspace(_chan)>=MAVLINK_MSG_ID_COMMAND_LONG_LEN+12) {
            mavlink_msg_command_long_send(_chan, _sys, _comp,
                RENOVA_ACCELCAL_VEHICLE_POS, 0, _position, 0, 0, 0, 0, 0, 0);
            last_prompt=now;
        }
        // Copter's delay callback owns RX and calls handle_message. Avoid a
        // second packet buffer on this stack and competing serial consumers.
        if (_confirmed) return true;
        // >=5 ms lets the configured Copter delay callback service RX/heartbeat.
        hal.scheduler->delay(10);
    }
    hal.console->println_P(PSTR("Timed out waiting for user response"));
    return false;
}

void AP_InertialSensor_UserInteract_MAVLink::_printf_P(const prog_char* fmt, ...)
{
    char msg[50];
    memset(msg, 0, sizeof(msg));
    va_list ap;
    va_start(ap, fmt);
    hal.util->vsnprintf_P(msg, sizeof(msg), (const prog_char_t *)fmt, ap);
    va_end(ap);
    const size_t len=strlen(msg);
    if (len && msg[len-1]=='\n') msg[len-1]=0;
    const uint32_t start=hal.scheduler->millis();
    while (comm_get_txspace(_chan)<MAVLINK_NUM_NON_PAYLOAD_BYTES+(int)sizeof(mavlink_statustext_t)) {
        if ((uint32_t)(hal.scheduler->millis()-start)>=1000U) return;
        hal.scheduler->delay(10);
    }
    mavlink_msg_statustext_send(_chan, SEVERITY_USER_RESPONSE, msg);
}
