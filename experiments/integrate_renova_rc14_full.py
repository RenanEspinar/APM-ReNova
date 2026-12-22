#!/usr/bin/env python3
"""RC14 experimental, opt-in CH7 arm/stop/LAND. Receiver bench verification required."""
import pathlib
import subprocess
import sys
here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1]).resolve()
subprocess.run([sys.executable,str(here/"integrate_renova_rc13_full.py"),str(root)],check=True)

def patch(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old)
    p.write_text(s.replace(old,new))

(root/"ArduCopter/renova_ch7.h").write_bytes((here/"rc14/renova_ch7.h").read_bytes())
patch("ArduCopter/Parameters.h","        k_param_renova_fltmode_ch = 207,",
      "        k_param_renova_fltmode_ch = 207,\n        k_param_renova_ch7_arm = 208,")
patch("ArduCopter/Parameters.h","    AP_Int8         renova_fltmode_ch;",
      "    AP_Int8         renova_fltmode_ch;\n    AP_Int8         renova_ch7_arm;")
patch("ArduCopter/Parameters.pde","    // @Param: FLTMODE_CH", """    // @Param: RENOVA_CH7_ARM
    // @DisplayName: Experimental CH7 safety switch
    // @Description: 0 disabled. 1 enables stop/arm/LAND only after receiver failsafe validation. Requires CH7_OPT=0, radio failsafe and all arming checks. Low can stop motors in flight.
    // @Values: 0:Disabled,1:Experimental
    // @User: Advanced
    GSCALAR(renova_ch7_arm, "RENOVA_CH7_ARM", 0),

    // @Param: FLTMODE_CH""")
patch("ArduCopter/ArduCopter.pde","#include <stdarg.h>",'#include <stdarg.h>\n#include "renova_ch7.h"')
patch("ArduCopter/ArduCopter.pde","} failsafe;", """} failsafe;
static uint32_t renova_rc_frame_ms;
static bool renova_rc_frame_ok;
static bool renova_ch7_lockout;
static RenovaCh7 renova_ch7;""")
# The legacy APM2 bulk read does not consume the new-input flag. When this
# optional feature is on, explicitly consume it before taking the snapshot.
# This does NOT prove that the external PPM encoder sees a live RF link.
patch("ArduCopter/radio.pde","        hal.rcin->read(periods,8);", """        if (g.renova_ch7_arm == 1) {
            hal.rcin->read(6);
        }
        uint8_t renova_count = hal.rcin->read(periods,8);
        if (g.renova_ch7_arm == 1) {
            renova_rc_frame_ms = tnow_ms;
            renova_rc_frame_ok = renova_count >= 7 &&
                !failsafe.rc_override_active &&
                periods[rcmap.throttle()-1] >= (uint16_t)g.failsafe_throttle_value &&
                periods[rcmap.throttle()-1] <= 2200 &&
                periods[6] >= 900 && periods[6] <= 2100;
        }""")
patch("ArduCopter/motors.pde","static uint8_t auto_disarming_counter;", """static uint8_t auto_disarming_counter;

static bool renova_ch7_link_ok()
{
    return g.renova_ch7_arm == 1 && g.ch7_option == 0 &&
        g.arming_check == ARMING_CHECK_ALL &&
        g.failsafe_throttle != FS_THR_DISABLED &&
        ap.initialised && ap.rc_receiver_present &&
        !failsafe.rc_override_active && !failsafe.radio &&
        failsafe.radio_counter == 0 && renova_rc_frame_ok &&
        (uint32_t)(millis()-renova_rc_frame_ms) <= 200;
}

static bool renova_ch7_can_arm()
{
    return !renova_ch7_lockout && renova_ch7_link_ok() &&
        RenovaCh7::position(g.rc_7.radio_in) == 2 &&
        control_mode == STABILIZE && ap.land_complete &&
        ap.throttle_zero && g.rc_3.control_in <= 0;
}

static bool renova_ch7_service()
{
    RenovaCh7Action action=renova_ch7.update(millis(),g.rc_7.radio_in,
        renova_ch7_link_ok(),motors.armed());
    if (action==R7_DISARM) {
        if (!ap.land_complete) renova_ch7_lockout=true;
        init_disarm_motors();
        return true;
    }
    if (action==R7_LAND) {
        set_mode(LAND);
        return true;
    }
    if (action==R7_ARM) {
        if (renova_ch7_can_arm()) {
            pre_arm_checks(true);
            if (ap.pre_arm_check && arm_checks(true,false) && init_arm_motors()) {
                return true;
            }
        }
        AP_Notify::flags.arming_failed = true;
        return true;
    }
    return false;
}""")
patch("ArduCopter/motors.pde","    static int16_t arming_counter;\n\n    // ensure throttle is down",
      """    static int16_t arming_counter;
    if (renova_ch7_service()) {
        arming_counter=0;
        return;
    }

    // ensure throttle is down""")
# Retain stock arming/disarming paths; when opted in, no arming source may
# bypass the switch interlock or the in-flight stop latch.
patch("ArduCopter/motors.pde","    // exit immediately if already in this function\n    if (in_arm_motors) {",
      """    if (renova_ch7_lockout ||
        (g.renova_ch7_arm == 1 && !renova_ch7_can_arm())) return false;

    // exit immediately if already in this function
    if (in_arm_motors) {""")
patch("ArduCopter/motors.pde","    // finally actually arm the motors\n    motors.armed(true);",
      """    // First-arm calibration may have taken seconds; revalidate before spin.
    if (g.renova_ch7_arm == 1) {
        read_radio();
        if (!renova_ch7_can_arm()) {
            motors.output_min();
            ahrs.set_armed(false);
            ahrs.set_correct_centrifugal(false);
            ahrs.set_fast_gains(true);
            AP_Notify::flags.armed=false;
            failsafe_enable();
            in_arm_motors=false;
            return false;
        }
    }
    // finally actually arm the motors
    motors.armed(true);""")
# Leave enabling outside scoped v2 writes: use legacy parameter interface
# only after validation. Default is disabled and no RC13 calibration changes.
patch("ArduCopter/ArduCopter.pde","ReNova RC13 Full","ReNova RC14 Full")
print("RC14 experimental CH7 stop/arm/LAND, disabled by default; RF-loss bench validation mandatory.")
