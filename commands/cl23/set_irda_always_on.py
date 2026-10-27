"""commands/cl23/set_irda_always_on.py — IrDA Always On (CMD 117)

enable 1 = IrDA tetap hidup tanpa session timeout (device juga tidak tidur,
           Stop mode diblok selama pin power IrDA aktif)
enable 0 = kembali ke session timeout normal
RAM-only: reset device mengembalikan perilaku normal. Berguna di jig supaya
sesi IrDA tidak putus di tengah sequence panjang.

PERHATIAN (firmware):
- Butuh app >= v1.37.1. Di v1.36.0..v1.37.0 enable membalas ACK dengan header
  rusak (01 00 00 0C ...) sehingga tidak pernah cocok -> Timeout, padahal
  mode SUDAH aktif.
- Selama ON, IRDA_DISABLE (cmd 1) TIDAK mematikan IrDA. Jalankan step
  set_irda_always_off sebelum irda_disable / standby.
Referensi: SWM_Test_Scripts/Src/SetIrdaAlwaysOn.py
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


class SetIrdaAlwaysOn(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        self._enable = int((params or {}).get("enable", 1))

    def execute(self) -> str:
        if self._enable not in (0, 1):
            return f"NG:enable harus 0 atau 1, sekarang {self._enable}"
        result = self.xfer(CmdId.SET_IRDA_ALWAYS_ON, bytes([self._enable]))
        if result.error == "Timeout" and self._enable:
            return ("NG:Timeout - firmware < v1.37.1 membalas ACK dengan header rusak; "
                    "mode kemungkinan sudah ON, update firmware ke v1.37.1")
        if not result.valid and result.error != "ACK":
            return f"NG:{result.error}"
        state = "ON" if self._enable else "OFF"
        _log.debug("  IrDA always-on %s → OK", state)
        return f"OK:IrDA always-on {state}"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert SetIrdaAlwaysOn(params={"enable": 2}).execute().startswith("NG:enable")
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(SetIrdaAlwaysOn(params={"enable": 1}).execute())
    sm.disconnect_all()
