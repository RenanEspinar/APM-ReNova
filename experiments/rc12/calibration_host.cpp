// Host fixtures for the actual integrated firmware adapter and command branches.
#include <cassert>
#include <cmath>
#include <deque>
#include <vector>
#include <limits>
#include <iostream>
#include <string>
#include "AP_HAL.h"
#include "GCS_MAVLink.h"

static uint32_t now_ms, elapsed_ms;
static uint16_t txspace=255;
static unsigned prompts, timeout_messages, delay_calls;
static std::deque<uint8_t> rx;
static std::vector<uint8_t> tx;
static void (*delay_hook)();
static void service_rx();
mavlink_system_t mavlink_system={1,1,0,0,0,0};
static uint32_t renova_now_ms() { return now_ms; }
bool renova_use_mavlink2() { return true; }
#include "mavlink_helpers.h"
void comm_send_ch(mavlink_channel_t,uint8_t b) { tx.push_back(b); }
uint16_t comm_get_txspace(mavlink_channel_t) { return txspace; }
uint16_t comm_get_available(mavlink_channel_t) { return rx.size(); }
uint8_t comm_receive_ch(mavlink_channel_t) { uint8_t b=rx.front();rx.pop_front();return b; }
uint32_t AP_HAL::Scheduler::millis() { return now_ms; }
void AP_HAL::Scheduler::delay(uint16_t ms) {
    now_ms+=ms;elapsed_ms+=ms;++delay_calls;
    if(delay_hook) delay_hook();
    service_rx();
}
void AP_HAL::Console::println_P(const char*) { ++timeout_messages; }
static AP_HAL::Scheduler scheduler;
static AP_HAL::Console console;
static AP_HAL::Util util;
static AP_HAL::HAL mock_hal={&scheduler,&console,&util};
const AP_HAL::HAL& hal=mock_hal;
#include "AP_InertialSensor_UserInteract_MAVLink.cpp"
static void service_rx() {
    const unsigned available=rx.size();
    for(unsigned i=0;i<available;++i) {
        mavlink_message_t msg;mavlink_status_t status;
        if(mavlink_parse_char(0,comm_receive_ch(MAVLINK_COMM_0),&msg,&status))
            AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&msg);
    }
}

static mavlink_message_t pose(float position,uint8_t sys=255,uint8_t comp=190,uint8_t target=0,uint8_t tc=0) {
    mavlink_message_t msg;
    mavlink_msg_command_long_pack(sys,comp,&msg,target,tc,42429,0,position,0,0,0,0,0,0);
    return msg;
}
static unsigned expected_position;
static bool use_wire;
static bool wire_v2;
#include "poses.inc"
static bool junk;
static void answer() {
    if(junk) {
        // Continuous traffic must not prevent the deadline from being checked.
        for(unsigned i=0;i<32;++i) rx.push_back(0x55);
        return;
    }
    if(elapsed_ms<50) return;
    mavlink_message_t m=pose(expected_position);
    if(wire_v2) {
        for(uint8_t b:poses[expected_position-1]) rx.push_back(b);
    } else if(use_wire) {
        uint8_t buffer[128];unsigned n=mavlink_msg_to_send_buffer(buffer,&m);
        for(unsigned i=0;i<n;++i) rx.push_back(buffer[i]);
    } else AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
}
static void reset(uint32_t start=0) {
    now_ms=start;elapsed_ms=0;delay_calls=0;timeout_messages=0;txspace=255;
    rx.clear();tx.clear();delay_hook=NULL;junk=false;use_wire=false;wire_v2=false;
    mavlink_reset_channel_status(0);
}
// Lightweight sensor and vehicle boundary mocks. The tested control flow below
// is extracted from the integrated GCS source, not reimplemented in the test.
struct Vector3f {
    float x,y,z;
    Vector3f(float a=0,float b=0,float c=0):x(a),y(b),z(c){}
    float length() const { return sqrtf(x*x+y*y+z*z); }
    void operator+=(const Vector3f&a) {x+=a.x;y+=a.y;z+=a.z;}
    void operator/=(float a) {x/=a;y/=a;z/=a;}
};
float radians(float x) {return x*3.14159265358979323846f/180;}
static bool renova_calibrating, in_mavlink_delay;
class RenovaCalibrationGuard {
public: RenovaCalibrationGuard(){renova_calibrating=true;} ~RenovaCalibrationGuard(){renova_calibrating=false;}
};
static struct Motors {bool value;bool armed(){return value;}} motors;
static struct App {bool initialised,rc_receiver_present;} ap;
static struct Failsafe {bool radio;} failsafe;
static struct Barometer {bool ok;bool healthy(){return ok;}} barometer;
static struct INS {
    Vector3f a,w;bool ok,cal_ok,gyro_ok;unsigned reads;
    void update(){++reads;}
    Vector3f get_accel(){return a;} Vector3f get_gyro(){return w;}
    bool healthy(){return ok;} void init_gyro(){}
    bool gyro_calibrated_ok_all(){return gyro_ok;}
    bool calibrate_accel(AP_InertialSensor_UserInteract*,float&r,float&p){r=.01f;p=.02f;return cal_ok;}
} ins;
static struct AHRS {Vector3f trim;unsigned saves;void set_trim(Vector3f v){trim=v;++saves;}void reset_gyro_drift(){}} ahrs;
static struct Compass {unsigned saves;void set_and_save_offsets(int,float,float,float){++saves;}} compass;
static unsigned baro_calls,radio_calls;
static void init_barometer(bool){++baro_calls;} static void trim_radio(){++radio_calls;}
static uint8_t mavlink_compassmot(mavlink_channel_t){return MAV_RESULT_ACCEPTED;}
static unsigned dispatches;
static void dispatch(mavlink_channel_t chan,mavlink_message_t*msg) {
#include "dispatch_guard.inc"
    ++dispatches;
}
static std::string calibration_text;
#define SEVERITY_HIGH 3
static void send_text_P(uint8_t,const char *s) { calibration_text=s; }
static uint8_t run_command(mavlink_message_t &message) {
    calibration_text.clear();
    mavlink_message_t *msg=&message;
    mavlink_command_long_t packet;mavlink_msg_command_long_decode(msg,&packet);
    mavlink_channel_t chan=MAVLINK_COMM_0;
    uint8_t result=MAV_RESULT_FAILED;
    switch(packet.command) {
#include "calibration_cases.inc"
    default:break;
    }
    assert(!renova_calibrating);
    return result;
}
static mavlink_message_t calibration(float p1=0,float p3=0,float p4=0,float p5=2) {
    mavlink_message_t m;
    mavlink_msg_command_long_pack(255,190,&m,1,1,241,0,p1,0,p3,p4,p5,0,0);
    return m;
}
static unsigned cases;
static void check(bool condition){++cases;assert(condition);}
static void incorrect_answers() {
    const float positions[]={0,7,2,1.5f,std::numeric_limits<float>::quiet_NaN()};
    for(float p:positions){auto m=pose(p);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);}
    auto m=pose(1,254);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
    m=pose(1,255,191);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
    m=pose(1,255,190,2);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
    m=pose(1,255,190,1,42);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
    m=pose(1);AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_1,&m);
}
static void legacy_answer() {
    mavlink_message_t m;
    mavlink_msg_command_ack_pack(255,190,&m,1,expected_position);
    AP_InertialSensor_UserInteract_MAVLink::handle_message(MAVLINK_COMM_0,&m);
}
int main() {
    // USB disconnect, counter rollover, wrong sender/channel/target and TX stall.
    for(uint32_t start:{0U,0xfffffff0U}) {
        for(unsigned mode=0;mode<4;++mode){
            reset(start);
            AP_InertialSensor_UserInteract_MAVLink session(MAVLINK_COMM_0,255,190);
            if(mode==1)delay_hook=incorrect_answers;
            if(mode==2)txspace=0;
            if(mode==3){junk=true;delay_hook=answer;}
            check(!session.blocking_read());check(elapsed_ms==30000);check(timeout_messages==1);
        }
    }
    for(unsigned mode=0;mode<4;++mode){
        reset();use_wire=mode==1;wire_v2=mode==3;
        AP_InertialSensor_UserInteract_MAVLink session(MAVLINK_COMM_0,255,190);
        for(expected_position=1;expected_position<=6;++expected_position){
            elapsed_ms=0;delay_hook=mode==2?legacy_answer:answer;
            check(session.blocking_read());check(elapsed_ms<1000);
        }
    }
    reset();txspace=0;
    {AP_InertialSensor_UserInteract_MAVLink s(MAVLINK_COMM_0);s._printf_P("");check(elapsed_ms==1000);}
    reset();
    {AP_InertialSensor_UserInteract_MAVLink s(MAVLINK_COMM_0);s._printf_P("OK\n");
     check(tx.size()==15 && tx[10]==5 && tx[11]=='O' && tx[12]=='K');
     // v2 trims zero-filled payload after text, not stack garbage.
    }
    // Guard blocks every non-heartbeat message while a calibration is active.
    reset();dispatches=0;renova_calibrating=true;
    for(unsigned id=0;id<256;++id){mavlink_message_t m={};m.msgid=id;dispatch(MAVLINK_COMM_0,&m);}
    check(dispatches==1);renova_calibrating=false;
    // Level numeric signs and persistence boundary using corrected SI samples.
    motors.value=false;ap.initialised=true;ins.ok=true;ins.gyro_ok=true;
    auto cmd=calibration();
    for(float roll:{-8.0f,0.0f,8.0f})for(float pitch:{-8.0f,0.0f,8.0f}){
        float r=radians(roll),p=radians(pitch);
        ins.a=Vector3f(9.80665f*sinf(p),-9.80665f*sinf(r)*cosf(p),-9.80665f*cosf(r)*cosf(p));
        ins.w=Vector3f();ins.reads=0;ahrs.saves=0;
        check(run_command(cmd)==MAV_RESULT_ACCEPTED);check(ins.reads==32);check(ahrs.saves==1);
        check(fabsf(ahrs.trim.x-r)<1e-5f);check(fabsf(ahrs.trim.y-p)<1e-5f);
    }
    ins.a=Vector3f(0,0,-9.80665f);
    for(unsigned mode=0;mode<7;++mode){
        ahrs.saves=0;ins.ok=true;ins.w=Vector3f();ins.a=Vector3f(0,0,-9.80665f);
        motors.value=mode==0;ap.initialised=mode!=1;in_mavlink_delay=mode==2;
        if(mode==3)ins.ok=false;if(mode==4)ins.w.x=.1f;
        if(mode==5)ins.a.z=0;if(mode==6)ins.a.x=std::numeric_limits<float>::quiet_NaN();
        ins.reads=0;
        check(run_command(cmd)==((mode==1 || mode==2)?MAV_RESULT_TEMPORARILY_REJECTED:MAV_RESULT_FAILED));
        check(ahrs.saves==0);
        if(mode<3) check(ins.reads==0);
        const char *expected[]={"armed","startup","startup","unhealthy","motion","magnitude","magnitude"};
        check(calibration_text.find(expected[mode])!=std::string::npos);
    }
    motors.value=false;ap.initialised=true;in_mavlink_delay=false;ins.ok=true;ins.w=Vector3f();
    ins.a=Vector3f(9.80665f*sinf(radians(11)),0,-9.80665f*cosf(radians(11)));
    ahrs.saves=0;check(run_command(cmd)==MAV_RESULT_FAILED);check(ahrs.saves==0);check(calibration_text.find("tilt")!=std::string::npos);
    auto six=calibration(0,0,0,1);
    for(bool success:{false,true}){ins.cal_ok=success;ahrs.saves=0;
        check(run_command(six)==(success?MAV_RESULT_ACCEPTED:MAV_RESULT_FAILED));check(ahrs.saves==(success?1U:0U));}
    auto gyro=calibration(1,0,0,0);
    for(bool success:{false,true}){ins.gyro_ok=success;check(run_command(gyro)==(success?MAV_RESULT_ACCEPTED:MAV_RESULT_FAILED));}
    auto baro=calibration(0,1,0,0);
    for(bool success:{false,true}){barometer.ok=success;baro_calls=0;
        check(run_command(baro)==(success?MAV_RESULT_ACCEPTED:MAV_RESULT_FAILED));check(baro_calls==(success?1U:0U));}
    auto radio=calibration(0,0,1,0);
    for(bool present:{false,true})for(bool fs:{false,true}){
        ap.rc_receiver_present=present;failsafe.radio=fs;radio_calls=0;
        bool success=present&&!fs;
        check(run_command(radio)==(success?MAV_RESULT_ACCEPTED:MAV_RESULT_FAILED));check(radio_calls==(success?1U:0U));}
    std::cout<<"{\"calibration_assertions\":"<<cases<<",\"mock_time\":true,\"physical_imu\":false,\"sanitizers\":[\"address\",\"undefined\"]}\n";
}
