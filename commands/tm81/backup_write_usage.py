"""commands/tm81/backup_write_usage.py — Tulis usage history (CMD 0x19)

Kirim: day(1B) + month(1B) + (year-2000)(1B) + usage
  day=0 → seluruh bulan: 31 x u32 LE dari whole_month_usage_m3 (kurang dari
          31 entri = sisa diisi 0)
  day>0 → satu hari: 1 x u32 LE dari daily_usage_m3
Nilai = m3 x 100, dibulatkan (dulu int(round(v, 2) * 100) bisa turun 1 karena
floating point, mis. 0.29 -> 28).

Dulu mode bulanan mengirim usage TANPA header day/month/year, jadi firmware
membaca 3 byte pertama usage sebagai tanggal.
Referensi: SWM_Test_Scripts/Src/BackupWriteUsage.py
"""
try:
    from commands.tm81.base import TM81Command, CmdId
    from commands.tm81.backup_read_usage import _check_date
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.tm81.base import TM81Command, CmdId
    from commands.tm81.backup_read_usage import _check_date
from datetime import datetime
import logging
_log = logging.getLogger(__name__)


def build_payload(day: int, month: int, year: int, daily_m3: float = 0.0,
                  month_m3: list = None) -> bytes:
    values = [daily_m3] if day else (list(month_m3 or []) + [0.0] * 31)[:31]
    usage = b"".join(int(round(v * 100)).to_bytes(4, "little") for v in values)
    return bytes([day, month, year - 2000]) + usage


class BackupWriteUsage(TM81Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        now = datetime.now()
        self._day              = int(p.get("day",   1))
        self._month            = int(p.get("month", now.month))
        self._year             = int(p.get("year",  now.year))
        self._daily_usage_m3   = p.get("daily_usage_m3",  0.0)
        self._monthly_usage_m3 = p.get("whole_month_usage_m3", [0.0] * 31)

    def execute(self) -> str:
        err = _check_date(self._day, self._month, self._year)
        if err:
            return f"NG:{err}"

        data = build_payload(self._day, self._month, self._year,
                             self._daily_usage_m3, self._monthly_usage_m3)
        result = self.xfer(CmdId.USAGE_HISTORY_WRITE, data)
        if not result.valid and result.error not in ("ACK",):
            return f"NG:{result.error}"
        when = (f"{self._month:02d}/{self._year} (sebulan)" if self._day == 0
                else f"{self._day:02d}/{self._month:02d}/{self._year}")
        _log.debug("  Backup Write Usage %s → OK", when)
        return f"OK:{when}"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    p = build_payload(0, 1, 2026, month_m3=[0.29, 1])
    assert p[:3] == bytes([0, 1, 26]) and len(p) == 3 + 124
    assert int.from_bytes(p[3:7], "little") == 29          # bukan 28
    assert int.from_bytes(p[7:11], "little") == 100
    assert build_payload(5, 1, 2026, 1.5) == bytes([5, 1, 26]) + (150).to_bytes(4, "little")

    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = BackupWriteUsage(params={}).execute()
    print(result)
    sm.disconnect_all()
