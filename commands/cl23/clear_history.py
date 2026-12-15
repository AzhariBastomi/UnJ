"""commands/cl23/clear_history.py — Clear Usage History (CMD 122 / 0x7A)

Menghapus history pemakaian: EEPROM page 0..23 ditulis kosong. Request tanpa
payload. Device ACK hanya setelah SEMUA page terhapus; page yang gagal
menghentikan sapuan dan device membalas NAK (page sebelumnya sudah kosong,
sesudahnya tetap) — aman dijalankan ulang.

Yang TIDAK disentuh: identitas/SN, config LoRa, checkpoint RTC, page 56
(sesi Bootloader). Ini hapus history saja, BUKAN factory reset — untuk itu
pakai factory_outgoing_reset. Tidak ada reset/reboot device.

Referensi: SWM_Test_Scripts/Src/ClearHistory.py (SCP 122, app v2.0.0+).
Firmware lama tidak mengenal cmd 122 -> NAK 0xE5.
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


class ClearHistory(CL23Command):
    def execute(self) -> str:
        result = self.xfer(CmdId.USR_HISTORY_CLEAR)
        if not result.valid and result.error != "ACK":
            return f"NG:{result.error}"
        _log.debug("  Clear history → OK")
        return "OK:Usage history dihapus (EEPROM page 0..23)"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert CmdId.USR_HISTORY_CLEAR == 122
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(ClearHistory().execute())
    sm.disconnect_all()
