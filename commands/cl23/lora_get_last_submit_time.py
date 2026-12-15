"""
commands/cl23/lora_get_last_submit_time.py — Get Last LoRa Submit Time (CMD 0x23)
Response payload (4 bytes): unix timestamp (little-endian).

Nilainya JAM DINDING device (last_active_ts + zona*3600), bukan UTC murni.
Zona dibaca dari USR_GET_CONFIG (byte 13; byte 12 di payload 14 B lama), usia
= sekarang - (epoch - zona*3600), +/-120 s = fresh. Cmd 8 gagal -> zona host
dan ditandai "approximate". Epoch 0 / 0xFFFFFFFF = belum pernah submit.
Params: require_fresh (default False) -> NG kalau stale (SWM hanya melaporkan).
Referensi: SWM_Test_Scripts/Src/LoraGetLastSubmitTime.py
"""

try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId

import datetime
import logging
import time
_log = logging.getLogger(__name__)


FRESH_TOLERANCE_S = 120
_CFG_TZ_OFFSET = 13


def submit_age_s(epoch: int, tz_hours: int, now: float) -> float:
    """Detik submit tertinggal dari `now`; positif = di belakang, negatif = di depan."""
    return now - (epoch - tz_hours * 3600)


class LoraGetLastSubmitTime(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        self._require_fresh = bool((params or {}).get("require_fresh", False))

    def _device_zone(self):
        r = self.xfer(CmdId.USR_GET_CONFIG)
        if not r.valid or len(r.payload) < 14:
            return None
        o = _CFG_TZ_OFFSET if len(r.payload) >= 15 else _CFG_TZ_OFFSET - 1
        b = r.payload[o]
        return b - 256 if b > 127 else b

    def execute(self) -> str:
        result = self.xfer(CmdId.GET_LAST_SUBMIT_TIME)
        if not result.valid:
            return f"NG:{result.error}"

        d = result.payload
        if len(d) < 4:
            return f"NG:payload terlalu pendek ({len(d)} bytes)"

        ts      = int.from_bytes(d[0:4], "little")
        dt_str  = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        self._ts = ts
        _log.debug(f"  Last Submit Time: {dt_str} (unix={ts})")
        if ts in (0, 0xFFFFFFFF):
            return f"OK:belum pernah submit ({ts}) — belum ada uplink"
        zone = self._device_zone()
        approx = zone is None
        if approx:
            zone = int((datetime.datetime.now().astimezone().utcoffset()
                        or datetime.timedelta(0)).total_seconds() // 3600)
        age = submit_age_s(ts, zone, time.time())
        fresh = abs(age) <= FRESH_TOLERANCE_S
        mins = int(abs(age) // 60)
        text = (f"{dt_str} (unix={ts}) | zona GMT{zone:+d}{' (zona host, approximate)' if approx else ''}"
                f" | {mins} min {'lalu' if age >= 0 else 'di depan jam host'}"
                f" | {'fresh' if fresh else 'stale'} (toleransi {FRESH_TOLERANCE_S} s)")
        if self._require_fresh and not fresh:
            return f"NG:{text}"
        return f"OK:{text}"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    # device wall clock = UTC + zona*3600; submit 60 s lalu di zona +7 -> usia 60 s
    assert submit_age_s(1_000_000 + 7 * 3600, 7, 1_000_060) == 60
    assert submit_age_s(1_000_000, 0, 1_000_000 - 30) == -30
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = LoraGetLastSubmitTime().execute()
    print(result)
    sm.disconnect_all()
