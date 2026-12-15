"""commands/cl23/backup_read_usage.py — Baca usage history (CMD 0x18)

Kirim 3 byte: day(1B) + month(1B) + (year-2000)(1B). Firmware butuh TEPAT 3
byte (tahun dipakai untuk cek jumlah hari / kabisat); frame 2 byte lama di-NAK.
day=0 → seluruh bulan (124 B = 31 hari x u32, hari 1 di offset 0),
day>0 → satu hari (4 B).

Slot EEPROM berisi PULSA MENTAH (firmware menyimpan user_data->last_counter
apa adanya), BUKAN m3. Pembagi tergantung resolusi counter device
(USR_GET_CONFIG byte 9): 1L→1000, 10L→100, 100L→10, 0.1L→10000. Sync Oktober
yang memakai "selalu /100" salah untuk resolusi selain 10L. Slot 0xFFFFFFFF =
tidak ada record (dilewati). Resolusi tak terbaca → ditampilkan pulsa mentah.

Satu run membaca HARI dulu lalu BULAN (seperti WorkflowFactory.historyBackup
di app commissioning): NAK (tidak ada record) = jawaban valid, tidak
menghentikan pembacaan berikutnya. Error transport tetap lanjut tapi NG.

Params: day (default 1, 0 = hanya bulan), month, year, res (override resolusi 0..3)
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

# Pulsa per m3 menurut byte resolusi USR_GET_CONFIG [9]: 1L, 10L, 100L, 0.1L.
_PULSE_DIVISOR = (10 ** 3, 10 ** 2, 10 ** 1, 10 ** 4)
HISTORY_UNAVAILABLE = 0xFFFFFFFF
_RESOLUTION_OFFSET = 9


def usage_divisor(resolution) -> float:
    """Pulsa per m3 untuk byte resolusi; 0 kalau tak dikenal / tak terbaca."""
    if isinstance(resolution, int) and 0 <= resolution < len(_PULSE_DIVISOR):
        return float(_PULSE_DIVISOR[resolution])
    return 0.0


def usage_text(pulses: int, divisor: float) -> str:
    if pulses == HISTORY_UNAVAILABLE:
        return "no record"
    if divisor > 0:
        return f"{pulses / divisor:.2f} m3"
    return f"{pulses} pulsa (mentah, resolusi tak diketahui)"


def read_resolution(cmd: CL23Command):
    """Byte resolusi counter dari USR_GET_CONFIG, None kalau gagal dibaca."""
    r = cmd.xfer(CmdId.USR_GET_CONFIG)
    if not r.valid or len(r.payload) <= _RESOLUTION_OFFSET:
        return None
    return r.payload[_RESOLUTION_OFFSET]


class BackupReadUsage(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        now = datetime.now()
        self._day   = int(p.get("day",   1))
        self._month = int(p.get("month", now.month))
        self._year  = int(p.get("year",  now.year))
        self._res   = p.get("res")

    def _read_range(self, day: int):
        """(answered, payload, error). answered=False → NAK = tidak ada record."""
        result = self.xfer(CmdId.USAGE_HISTORY_READ,
                           bytes([day, self._month, self._year - 2000]))
        if result.error == "NAK":
            return False, None, None
        if not result.valid:
            return True, None, result.error
        need = 124 if day == 0 else 4
        if len(result.payload) < need:
            return True, None, f"payload pendek ({len(result.payload)} B, harusnya {need})"
        return True, result.payload, None

    def execute(self) -> str:
        err = _check_date(self._day, self._month, self._year)
        if err:
            return f"NG:{err}"

        res = int(self._res) if self._res is not None else read_resolution(self)
        div = usage_divisor(res)
        lines, failed = [], []
        if div <= 0:
            lines.append("Resolusi counter tak diketahui — nilai ditampilkan sebagai pulsa mentah.")

        if self._day:
            when = f"{self._day:02d}/{self._month:02d}/{self._year}"
            answered, d, e = self._read_range(self._day)
            if not answered:
                lines.append(f"Tidak ada usage history untuk {when}")
            elif d is None:
                failed.append(f"hari {when}: {e}")
            else:
                lines.append(f"{when}: {usage_text(int.from_bytes(d[:4], 'little'), div)}")

        when = f"{self._month:02d}/{self._year}"
        answered, d, e = self._read_range(0)
        if not answered:
            lines.append(f"Tidak ada usage history untuk bulan {when}")
        elif d is None:
            failed.append(f"bulan {when}: {e}")
        else:
            rec = [f"Day {i + 1:2d}: {usage_text(int.from_bytes(d[i * 4:i * 4 + 4], 'little'), div)}"
                   for i in range(31)
                   if int.from_bytes(d[i * 4:i * 4 + 4], 'little') != HISTORY_UNAVAILABLE]
            lines.append(f"Bulan {when}:" + ("" if rec else " no record"))
            lines += rec

        body = "\n".join(lines)
        if failed:
            return f"NG:{'; '.join(failed)}\n{body}"
        _log.debug("  Backup Read Usage OK")
        return f"OK:{body}"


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
    # 1 m3 = 1000 / 100 / 10 / 10000 pulsa untuk 1L / 10L / 100L / 0.1L
    assert [usage_divisor(r) for r in (0, 1, 2, 3)] == [1000, 100, 10, 10000]
    assert usage_divisor(4) == 0 and usage_divisor(None) == 0
    assert usage_text(250, 100) == "2.50 m3" and usage_text(250, 1000) == "0.25 m3"
    assert usage_text(HISTORY_UNAVAILABLE, 100) == "no record"
    assert "250 pulsa" in usage_text(250, 0)

    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = BackupReadUsage(params={"day": 0}).execute()
    print(result)
    sm.disconnect_all()
