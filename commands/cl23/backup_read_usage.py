"""commands/cl23/backup_read_usage.py — Baca usage history (CMD 0x18)

Kirim 3 byte: day(1B) + month(1B) + (year-2000)(1B). Firmware butuh TEPAT 3
byte (tahun dipakai untuk cek jumlah hari / kabisat); frame 2 byte lama di-NAK.
day=0 → seluruh bulan (124 B = 31 hari x u32, hari 1 di offset 0),
day>0 → satu hari (4 B).

Nilai tersimpan = m3 x 100 (ditulis backup_write_usage), TIDAK tergantung
resolusi meter — jadi selalu dibagi 100.
NAK = bulan itu belum punya history (mis. sesudah factory reset) → OK, bukan error.
Referensi: SWM_Test_Scripts/Src/BackupReadUsage.py
"""
try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId
from datetime import datetime
import calendar
import logging
_log = logging.getLogger(__name__)


class BackupReadUsage(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        now = datetime.now()
        self._day   = int(p.get("day",   1))
        self._month = int(p.get("month", now.month))
        self._year  = int(p.get("year",  now.year))

    def execute(self) -> str:
        err = _check_date(self._day, self._month, self._year)
        if err:
            return f"NG:{err}"

        data = bytes([self._day, self._month, self._year - 2000])
        result = self.xfer(CmdId.USAGE_HISTORY_READ, data)
        when = (f"{self._month:02d}/{self._year}" if self._day == 0
                else f"{self._day:02d}/{self._month:02d}/{self._year}")
        if result.error == "NAK":
            return f"OK:Tidak ada usage history untuk {when}"
        if not result.valid:
            return f"NG:{result.error}"

        d = result.payload
        need = 124 if self._day == 0 else 4
        if len(d) < need:
            return f"NG:payload pendek ({len(d)} B, harusnya {need})"

        if self._day:
            val = int.from_bytes(d[:4], "little") / 100
            _log.debug(f"  {when}: {val:.2f} m3")
            return f"OK:{when}: {val:.2f} m3"

        lines = [f"Day {i + 1:2d}: {int.from_bytes(d[i * 4:i * 4 + 4], 'little') / 100:.2f} m3"
                 for i in range(31)]
        return f"OK:Bulan {when} — 31 hari\n" + "\n".join(lines)


def _check_date(day: int, month: int, year: int) -> "str | None":
    """Validasi tanggal (sama dengan SWM): day 0..31 (0 = sebulan), tidak boleh masa depan."""
    if not (1 <= month <= 12 and 0 <= day <= 31 and 2000 <= year <= 2255):
        return f"tanggal tidak valid (day={day} month={month} year={year})"
    if day and day > calendar.monthrange(year, month)[1]:
        return f"day {day} tidak ada di bulan {month}/{year}"
    if datetime(year, month, day or 1) > datetime.now():
        return "tanggal tidak boleh di masa depan"
    return None


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert _check_date(0, 1, 2026) is None
    assert _check_date(30, 2, 2026) is not None
    assert _check_date(1, 13, 2026) is not None
    assert _check_date(1, 1, 2999) is not None

    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = BackupReadUsage(params={"day": 0}).execute()
    print(result)
    sm.disconnect_all()
