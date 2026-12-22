#!/usr/bin/env python3
"""RC15 bench candidate: atomic motor-output permutation, latched at startup."""
import pathlib, subprocess, sys, itertools
here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1]).resolve()
subprocess.run([sys.executable,str(here/"integrate_renova_rc14_full.py"),str(root)],check=True)

def patch(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old)
    p.write_text(s.replace(old,new))

perms=list(itertools.permutations(range(4)))
packed=[sum(out<<(2*i) for i,out in enumerate(p)) for p in perms]
assert perms[7]==(1,0,3,2)
patch("ArduCopter/Parameters.h","        k_param_renova_ch7_arm = 208,",
      "        k_param_renova_ch7_arm = 208,\n        k_param_renova_mot_map = 209,")
patch("ArduCopter/Parameters.h","    AP_Int8         renova_ch7_arm;",
      "    AP_Int8         renova_ch7_arm;\n    AP_Int8         renova_mot_map;")
patch("ArduCopter/Parameters.pde","    // @Param: RENOVA_CH7_ARM", """    // @Param: RN_MOT_MAP
    // @DisplayName: Quad output permutation
    // @Description: APM2 quad only. Atomic index of lexicographically ordered permutations of OUT1..4. 0=standard, 7=2,1,4,3. Reboot required; verify all motors without propellers.
    // @Range: 0 23
    // @User: Advanced
    GSCALAR(renova_mot_map, "RN_MOT_MAP", 0),

    // @Param: RENOVA_CH7_ARM""")
p="libraries/AP_Motors/AP_Motors_Class.h"
patch(p,"    // enable - starts allowing signals to be sent to motors",
      """    // Set only during startup before any motor output is enabled.
    void set_renova_motor_map(uint8_t packed) { _renova_motor_map=packed; }

    // enable - starts allowing signals to be sent to motors""")
patch(p,"    // parameters\n    AP_CurveInt16_Size4",
      """    uint8_t _renova_motor_map;
    uint8_t motor_channel(uint8_t i) const {
#if CONFIG_HAL_BOARD == HAL_BOARD_APM2
        if (i<4) i=(_renova_motor_map>>(2*i)) & 3;
#endif
        return pgm_read_byte(&_motor_to_channel_map[i]);
    }

    // parameters
    AP_CurveInt16_Size4""")
p="libraries/AP_Motors/AP_Motors_Class.cpp"
patch(p,"    _rc_roll(rc_roll),","    _renova_motor_map(0xe4),\n    _rc_roll(rc_roll),")
patch(p,"pgm_read_byte(&_motor_to_channel_map[i])","motor_channel(i)")
p="libraries/AP_Motors/AP_MotorsMatrix.cpp"
s=(root/p).read_text()
assert s.count("pgm_read_byte(&_motor_to_channel_map[i])")==5
s=s.replace("pgm_read_byte(&_motor_to_channel_map[i])","motor_channel(i)")
assert s.count("RC_Channel_aux::disable_aux_channel(_motor_to_channel_map[motor_num]);")==1
s=s.replace("RC_Channel_aux::disable_aux_channel(_motor_to_channel_map[motor_num]);","RC_Channel_aux::disable_aux_channel(motor_channel(motor_num));")
(root/p).write_text(s)
patch("ArduCopter/radio.pde","    motors.set_update_rate(g.rc_speed);", """#if CONFIG_HAL_BOARD == HAL_BOARD_APM2 && FRAME_CONFIG == QUAD_FRAME
    // Latch once at boot, never during a later motor test or in flight.
    static bool map_latched;
    if (!map_latched) {
        static const uint8_t maps[24] PROGMEM = {"""+",".join(str(x) for x in packed)+"""};
        int8_t index=g.renova_mot_map.get();
        if (index<0 || index>=24) hal.scheduler->panic(PSTR("Invalid RN_MOT_MAP"));
        motors.set_renova_motor_map(pgm_read_byte(&maps[index]));
        map_latched=true;
    }
#endif
    motors.set_update_rate(g.rc_speed);""")
patch("libraries/GCS_MAVLink/GCS_Common.cpp",'    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;',
      """    if (strcmp_P(key, PSTR("FLTMODE_CH")) == 0) return;
    if (strcmp_P(key, PSTR("RN_MOT_MAP")) == 0 &&
        (!(packet.param_value>=0 && packet.param_value<=23) ||
         packet.param_value!=(uint8_t)packet.param_value)) return;""")
# Keep native MAVLink1 setup and allow bounded writes in scoped v2 too.
p="libraries/GCS_MAVLink/include/mavlink/v1.0/renova_rx_probe.h"
patch(p,"        if (!allowed) return 2;", """        if (!allowed && RENOVA_KEY(name,"RN_MOT_MAP")) {
            allowed=value>=0 && value<=23 && value==(uint8_t)value;
        }
        if (!allowed) return 2;""")
patch("ArduCopter/ArduCopter.pde","ReNova RC14 Full","ReNova RC16 Full")
print("RC15: 24 atomic motor permutations, startup-only; profile 7 = OUT2,1,4,3.")
