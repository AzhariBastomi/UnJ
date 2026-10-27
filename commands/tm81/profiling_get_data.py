"""commands/tm81/profiling_get_data.py — Get Profiling (CMD 0x27)

RX payload 148 byte (u32 LE semua):
  [0]  uptime_s   [4] charge_uAh   [8] flags
  [12..] per state: [seconds][uAh] — 15 mode + 2 jenis TX (urutan = enum
         firmware profiling_mode_t / profiling_tx_kind_t)
Hanya ada di build DEBUG (APP_LOG_ENABLED); image release membalas NAK.
Referensi: SWM_Test_Scripts/Src/ProfilingGetData.py
"""
import logging
_log = logging.getLogger(__name__)
try:
    from commands.tm81.base import TM81Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.tm81.base import TM81Command, CmdId

STATE_NAMES = [
    "MCU_RUN", "MCU_SLEEP", "MCU_STOP",
    "RADIO_SLEEP", "RADIO_RC", "RADIO_XOSC", "RADIO_FS", "RADIO_RX",
    "SENSOR_IDLE", "SENSOR_READ", "SENSOR_CALIBRATE",
    "IRDA_OFF", "IRDA_IDLE", "IRDA_RX", "IRDA_TX",
    "TX_JOIN", "TX_UPLINK",
]
PAYLOAD_LEN = 12 + 8 * len(STATE_NAMES)   # 148


def parse(d: bytes) -> dict:
    u32 = lambda o: int.from_bytes(d[o:o + 4], "little")
    return {
        "uptime_s": u32(0), "charge_uah": u32(4), "flags": u32(8),
        "states": {n: (u32(12 + 8 * i), u32(16 + 8 * i)) for i, n in enumerate(STATE_NAMES)},
    }


class ProfilingGetData(TM81Command):
    def execute(self) -> str:
        result = self.xfer(CmdId.GET_PROFILING)
        if result.error == "NAK":
            return "NG:NAK - command profiling hanya ada di firmware build debug"
        if not result.valid:
            return f"NG:{result.error}"
        if len(result.payload) < PAYLOAD_LEN:
            return f"NG:payload pendek ({len(result.payload)} B, harusnya {PAYLOAD_LEN})"
        info = parse(result.payload)
        brief = (f"Uptime: {info['uptime_s']} s | "
                 f"Konsumsi: {info['charge_uah'] / 1000:.3f} mAh")
        detail = [f"Flags              : 0x{info['flags']:08X}"] + [
            f"{n:<19}: {sec} s, {uah} uAh" for n, (sec, uah) in info["states"].items()]
        return f"OK:{brief}\n" + "\n".join(detail)


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    _d = (100).to_bytes(4, "little") + (2500).to_bytes(4, "little") + bytes(4) + bytes(8 * 16) \
         + (7).to_bytes(4, "little") + (9).to_bytes(4, "little")
    _i = parse(_d)
    assert len(_d) == PAYLOAD_LEN and _i["uptime_s"] == 100 and _i["states"]["TX_UPLINK"] == (7, 9)
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(ProfilingGetData().execute())
    sm.disconnect_all()
