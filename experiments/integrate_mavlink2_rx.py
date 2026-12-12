#!/usr/bin/env python3
"""Integrate the read-only RX experiment on top of the USB TX alpha."""
import pathlib
import subprocess
import sys

here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(here/"integrate_mavlink2_tx.py"),str(root)],check=True)
p=root/"libraries/GCS_MAVLink/include/mavlink/v1.0/mavlink_helpers.h"
p.with_name("renova_rx_probe.h").write_bytes((here/"renova_rx_probe.h").read_bytes())
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('#include "renova_tx_probe.h"', '#include "renova_tx_probe.h"\n#include "renova_rx_probe.h"')
replace('(msgid == 0 || msgid == 30)', '(msgid == 0 || msgid == 30 || msgid == 22)')
replace('\tstatus->msg_received = 0;\n\n\tswitch (status->parse_state)', '''\tstatus->msg_received = 0;
    // One USB-only streaming parser, no extra payload buffer.
    // Only CRC-valid unsigned parameter READ/LIST messages are dispatched.
    static RenovaRx renova_rx;
    if (chan == MAVLINK_COMM_0) {
        if (status->parse_state <= MAVLINK_PARSE_STATE_IDLE) {
            renova_rx.remaining = 0;
            if (c == 0xfd) {
                renova_rx_start(renova_rx);
                status->parse_state = MAVLINK_PARSE_STATE_GOT_STX;
                return 0;
            }
        } else if (renova_rx.remaining) {
            uint8_t result = renova_rx_byte(renova_rx, c,
                reinterpret_cast<uint8_t *>(_MAV_PAYLOAD_NON_CONST(rxmsg)));
            if (!result) return 0;
            status->parse_state = MAVLINK_PARSE_STATE_IDLE;
            if (result == 1) {
                rxmsg->magic = MAVLINK_STX;
                rxmsg->len = renova_rx.id == 20 ? 20 : 2;
                rxmsg->seq = renova_rx.seq;
                rxmsg->sysid = renova_rx.sys;
                rxmsg->compid = renova_rx.comp;
                rxmsg->msgid = renova_rx.id;
                // Normalize the accepted read request to legacy internal layout.
                mavlink_start_checksum(rxmsg);
                const uint8_t *head = &rxmsg->len;
                for (uint8_t i=0; i<5; ++i) mavlink_update_checksum(rxmsg,head[i]);
                for (uint8_t i=0; i<rxmsg->len; ++i)
                    mavlink_update_checksum(rxmsg,(uint8_t)_MAV_PAYLOAD(rxmsg)[i]);
                mavlink_update_checksum(rxmsg,MAVLINK_MESSAGE_CRC(rxmsg->msgid));
                mavlink_ck_a(rxmsg)=(uint8_t)rxmsg->checksum;
                mavlink_ck_b(rxmsg)=(uint8_t)(rxmsg->checksum>>8);
                memcpy(r_message,rxmsg,sizeof(*rxmsg));
                status->msg_received=1;
                status->current_rx_seq=rxmsg->seq;
                ++status->packet_rx_success_count;
            } else {
                ++status->parse_error;
            }
            r_mavlink_status->current_rx_seq=status->current_rx_seq+1;
            r_mavlink_status->packet_rx_success_count=status->packet_rx_success_count;
            r_mavlink_status->packet_rx_drop_count=status->parse_error;
            status->parse_error=0;
            return status->msg_received;
        }
    }

\tswitch (status->parse_state)''')
p.write_text(s)
print("USB MAVLink2 read-only RX integrated; PARAM_VALUE added to experimental TX.")
