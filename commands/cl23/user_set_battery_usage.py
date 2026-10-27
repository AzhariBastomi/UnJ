"""commands/cl23/user_set_battery_usage.py — Set Battery Usage (CMD 116)

Set akumulasi pemakaian baterai (u16 LE, mAh) lalu simpan ke EEPROM.
HANYA build debug (release tidak punya command ini) dan hanya saat device
idle — sesi aktif / radio sibuk / di atas kapasitas sel = NAK.
Referensi: SWM_Test_Scripts/Src/UserSetBatteryUsage.py
"""
import logging
_log = logging.getLogger(__name__)
try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId

# = firmware calestek_FG_BATTERY_CAPACITY_MAH. Device tetap yang memutuskan;
# batas lokal cuma mengubah NAK jadi pesan yang jelas.
CELL_CAPACITY_MAH = 6800


class UserSetBatteryUsage(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        self._usage = int((params or {}).get("usage_mah", 0))

    def execute(self) -> str:
        if not 0 <= self._usage <= CELL_CAPACITY_MAH:
            return f"NG:usage harus 0..{CELL_CAPACITY_MAH} mAh, sekarang {self._usage}"
        result = self.xfer(CmdId.SET_BATTERY_USAGE, self._usage.to_bytes(2, "little"))
        if result.error == "NAK":
            return "NG:NAK — di atas kapasitas sel, device sibuk, atau bukan build debug"
        if not result.valid and result.error != "ACK":
            return f"NG:{result.error}"
        _log.debug("  Battery usage = %d mAh → OK", self._usage)
        return f"OK:Battery usage {self._usage} mAh"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert UserSetBatteryUsage(params={"usage_mah": 7000}).execute().startswith("NG:usage")
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(UserSetBatteryUsage(params={"usage_mah": 0}).execute())
    sm.disconnect_all()
