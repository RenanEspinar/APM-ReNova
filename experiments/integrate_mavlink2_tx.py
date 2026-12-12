#!/usr/bin/env python3
"""Apply an opt-in bench-only MAVLink2 TX probe to the pinned upstream tree.
USB channel: encode only HEARTBEAT and ATTITUDE in MAVLink2 when room permits.
All remaining send paths and all receive/control paths remain legacy.
"""
import pathlib
import runpy
import sys
import subprocess

root=pathlib.Path(sys.argv[1])
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()=="36b405fb0b2b3ef77952e8c9f170dbcf1976cb30"
helpers=root/"libraries/GCS_MAVLink/include/mavlink/v1.0/mavlink_helpers.h"
source=runpy.run_path(str(pathlib.Path(__file__).with_name("mavlink2_tx_probe.py")))["SOURCE"]
# Keep the exact encoder tested on the host, with private names in the legacy TU.
source=source.replace("uint8_t renova_encode(", "static uint8_t renova_encode(")
source=source.replace("accumulate(", "renova_crc_accumulate(").replace("emit(", "renova_emit(")
source=source.replace("sink_t", "renova_sink_t")
header=helpers.with_name("renova_tx_probe.h")
header.write_text(source+"""
static void renova_uart_sink(uint8_t byte, void *ctx)
{
    comm_send_ch(*static_cast<mavlink_channel_t *>(ctx), byte);
}
""")
s=helpers.read_text()
anchor="MAVLINK_HELPER void _mavlink_send_uart(mavlink_channel_t chan, const char *buf, uint16_t len);"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n#include "renova_tx_probe.h"')
anchor="\tmavlink_status_t *status = mavlink_get_channel_status(chan);\n\tbuf[0] = MAVLINK_STX;"
assert s.count(anchor)==1
s=s.replace(anchor,"""\tmavlink_status_t *status = mavlink_get_channel_status(chan);
    // Experiment: two telemetry IDs only, USB only, unsigned.
    // Never change the legacy RX parser or command dispatch.
    // Preserve existing v1 behavior when there is insufficient TX room.
#if MAVLINK_CRC_EXTRA
    if (chan == MAVLINK_COMM_0 && (msgid == 0 || msgid == 30) &&
        length > 0 && length <= 104 &&
        comm_get_txspace(chan) >= (uint16_t)length + 12) {
        const uint8_t sent = renova_encode(msgid,
            reinterpret_cast<const uint8_t *>(packet), length,
            status->current_tx_seq, mavlink_system.sysid,
            mavlink_system.compid, crc_extra, renova_uart_sink, &chan);
        if (sent != 0) {
            status->current_tx_seq++;
            return;
        }
    }
#endif
\tbuf[0] = MAVLINK_STX;""")
helpers.write_text(s)
print("Applied experimental USB TX for HEARTBEAT and ATTITUDE only.")
