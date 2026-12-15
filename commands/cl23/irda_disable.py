"""commands/cl23/irda_disable.py — IrDA Disable (CMD 0x01)"""
import logging
_log = logging.getLogger(__name__)
try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId


class IrdaDisable(CL23Command):
    RETRIES = 1   # menutup sesi: kirim ulang ke sesi yang sudah tertutup percuma
    def execute(self) -> str:
        result = self.xfer(CmdId.IRDA_DISABLE)
        # 0xFE tunggal = device menutup sesi (itu jawabannya, SWM IrdaDisable.py)
        if not result.valid and result.error not in ("ACK", "SESSION_CLOSED"):
            return f"NG:{result.error}"
        _log.debug("  IrDA Disable → OK")
        return "OK:IrDA dinonaktifkan"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = IrdaDisable().execute()
    print(result)
    sm.disconnect_all()
