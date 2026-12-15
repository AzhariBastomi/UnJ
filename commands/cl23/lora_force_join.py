"""
commands/cl23/lora_force_join.py — Force LoRaWAN Join (CMD 0x26 / 38)

Hanya jalan kalau device dalam keadaan ACTIVATED. Balasan: payload 2 byte
[0] scp status, [1] activation status (1 = join dipicu, 0 = device deactivate);
payload 1 byte / ACK polos juga diterima (join dianggap diterima).
BYTE [0] MENENTUKAN DULU (SWM LoraForceJoin.py, sync 2026-12-15):
  0x11 ACK -> lanjut baca [1];  0x0F NAK (+0xE7 = silent mode);
  0xE6 = join TIDAK dimulai (jendela power-recovery, baterai <5% atau jam
  device lebih maju) — dulu terbaca "join dipicu" karena hanya [1] yang dibaca.
Dikirim sekali (retries=1), timeout 10 s: balasan telat tidak boleh memicu join kedua.
Firmware lama yang belum punya handler ini balas NAK.

Referensi: SWM_Test_Scripts/Src/LoraForceJoin.py (TSM_SCP_CMD_FORCE_JOIN_LORA).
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


class LoraForceJoin(CL23Command):
    # Join tidak boleh dipicu dua kali kalau balasan telat sampai.
    RETRIES = 1

    RECOVERY = 0xE6

    def execute(self) -> str:
        result = self.xfer(CmdId.FORCE_JOIN_LORA, timeout=10.0)
        if not result.valid and result.error != "ACK":
            return f"NG:{result.error}"

        d = result.payload
        if d and d[0] == self.RECOVERY:
            return ("NG:join tidak dimulai (0xE6) — jendela power-recovery, baterai <5% "
                    "atau jam device lebih maju; coba lagi nanti")
        if d and d[0] != 0x11:
            return f"NG:status tidak dikenal (0x{d[0]:02X})"
        if len(d) < 2:
            # Firmware balas ACK saja (tanpa status) — join dianggap terkirim.
            _log.debug("  Force join: ACK tanpa status activation")
            return "OK:Join dipicu (device tidak kirim status activation)"

        if d[1] == 1:
            _log.debug("  Force join: activation=1 → join dipicu")
            return "OK:Join dipicu"
        _log.debug("  Force join: activation=0 → device deactivate")
        return "NG:Device deactivate — join tidak dipicu"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = LoraForceJoin().execute()
    print(result)
    sm.disconnect_all()
