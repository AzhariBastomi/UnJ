"""commands/cl23/backup_write_usage.py — Tulis usage history (CMD 0x19)

Kirim: day(1B) + month(1B) + (year-2000)(1B) + usage
  day=0 → seluruh bulan: 31 x u32 LE dari whole_month_usage_m3 (kurang dari
          31 entri = sisa diisi 0)
  day>0 → satu hari: 1 x u32 LE dari daily_usage_m3

Input dalam m3, tapi slot EEPROM berisi PULSA MENTAH: tiap nilai dikali pembagi
resolusi counter device (USR_GET_CONFIG byte 9: 1L→1000, 10L→100, 100L→10,
0.1L→10000) dan dibulatkan (round(v*divisor), bukan int(round(v,2)*100) yang
bisa turun 1). Dulu selalu x100 — salah untuk resolusi selain 10L.
Resolusi tak terbaca / di luar 0..3 → NG (tidak menebak). Nilai di luar u32 → NG.

Params: day, month, year, daily_usage_m3, whole_month_usage_m3, res (override)
Referensi: SWM_Test_Scripts/Src/BackupWriteUsage.py
"""
try:
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.backup_read_usage import _check_date, usage_divisor, read_resolution
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.backup_read_usage import _check_date, usage_divisor, read_resolution
from datetime import datetime
import logging
_log = logging.getLogger(__name__)

_MAX_PULSES = 0xFFFFFFFF


def build_payload(day: int, month: int, year: int, daily_m3: float = 0.0,
                  month_m3: list = None, divisor: float = 100.0) -> bytes:
    """Header day/month/year + slot pulsa. ValueError kalau di luar 0..u32."""
    values = [daily_m3] if day else (list(month_m3 or []) + [0.0] * 31)[:31]
    pulses = [int(round(v * divisor)) for v in values]
    if any(p < 0 or p > _MAX_PULSES for p in pulses):
        raise ValueError("usage di luar jangkauan untuk resolusi ini")
    return bytes([day, month, year - 2000]) + b"".join(p.to_bytes(4, "little") for p in pulses)


class BackupWriteUsage(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        now = datetime.now()
        self._day              = int(p.get("day",   1))
        self._month            = int(p.get("month", now.month))
        self._year             = int(p.get("year",  now.year))
        self._daily_usage_m3   = p.get("daily_usage_m3",  0.0)
        self._monthly_usage_m3 = p.get("whole_month_usage_m3", [0.0] * 31)
        self._res              = p.get("res")

    def execute(self) -> str:
        err = _check_date(self._day, self._month, self._year)
        if err:
            return f"NG:{err}"

        res = int(self._res) if self._res is not None else read_resolution(self)
        div = usage_divisor(res)
        if div <= 0:
            return "NG:resolusi counter tak terbaca (USR_GET_CONFIG byte 9) — tidak bisa konversi m3 ke pulsa"

        try:
            data = build_payload(self._day, self._month, self._year,
                                 self._daily_usage_m3, self._monthly_usage_m3, div)
        except ValueError as e:
            return f"NG:{e}"
        result = self.xfer(CmdId.USAGE_HISTORY_WRITE, data)
        if not result.valid and result.error not in ("ACK",):
            return f"NG:{result.error}"
        when = (f"{self._month:02d}/{self._year} (sebulan)" if self._day == 0
                else f"{self._day:02d}/{self._month:02d}/{self._year}")
        _log.debug("  Backup Write Usage %s → OK", when)
        return f"OK:{when}"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    p = build_payload(0, 1, 2026, month_m3=[0.29, 1])        # 10L → x100
    assert p[:3] == bytes([0, 1, 26]) and len(p) == 3 + 124
    assert int.from_bytes(p[3:7], "little") == 29            # bukan 28
    assert int.from_bytes(p[7:11], "little") == 100
    assert build_payload(5, 1, 2026, 1.5) == bytes([5, 1, 26]) + (150).to_bytes(4, "little")
    assert int.from_bytes(build_payload(5, 1, 2026, 1.5, divisor=1000)[3:], "little") == 1500   # 1L
    assert int.from_bytes(build_payload(5, 1, 2026, 1.5, divisor=10)[3:], "little") == 15       # 100L
    assert int.from_bytes(build_payload(5, 1, 2026, 1.5, divisor=10000)[3:], "little") == 15000  # 0.1L
    try:
        build_payload(5, 1, 2026, 1e9, divisor=10000)
        raise SystemExit("harus ValueError")
    except ValueError:
        pass

    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = BackupWriteUsage(params={}).execute()
    print(result)
    sm.disconnect_all()
