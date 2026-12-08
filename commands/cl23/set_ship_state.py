"""commands/cl23/set_ship_state.py — Set Ship State (CMD 118 / 0x76)

Menulis state kirim ke customer secara atomik (config user + radio dalam satu
command), dipakai sesudah USR_FACTORY_RESET di lini produksi (SWM
StationRunner ST-100). Page 62 byte [5] = 0x5A menandai ter-commit.

TX 12 byte: [resolution][period][timezone s8][msg_type][dr][tx_power][adr]
            [dev_class][u32 rx1_ms]
Semua param WAJIB (tidak ada default — nilai salah ikut terkirim ke customer):
  resolution 0..3 (1L/10L/100L/0.1L)   period 0..7 (submit id)
  timezone -12..14                      msg_type 0..2
  dr 0..5   tx_power 0..7   adr 0/1     dev_class 0..2 (A/B/C)
  rx1_ms 0..4294967295 (ms)
Verifikasi sesudah ACK: page 62 byte [5] == 0x5A.
Referensi: SWM_Test_Scripts/Src/StationRunner.py st100(), validate_usage()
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

COMMIT_MAGIC = 0x5A
# (nama param, min, max) — urutan = urutan byte di payload
FIELDS = (("resolution", 0, 3), ("period", 0, 7), ("timezone", -12, 14),
          ("msg_type", 0, 2), ("dr", 0, 5), ("tx_power", 0, 7), ("adr", 0, 1),
          ("dev_class", 0, 2))


def build_payload(p: dict) -> bytes:
    """ValueError kalau ada param hilang / di luar jangkauan."""
    out = b""
    for name, lo, hi in FIELDS:
        if p.get(name) is None:
            raise ValueError(f"param '{name}' wajib diisi")
        v = int(p[name])
        if not lo <= v <= hi:
            raise ValueError(f"{name}={v} di luar {lo}..{hi}")
        out += (v & 0xFF).to_bytes(1, "little")
    if p.get("rx1_ms") is None:
        raise ValueError("param 'rx1_ms' wajib diisi")
    rx1 = int(p["rx1_ms"])
    if not 0 <= rx1 <= 0xFFFFFFFF:
        raise ValueError(f"rx1_ms={rx1} di luar u32")
    return out + rx1.to_bytes(4, "little")


class SetShipState(CL23Command):
    RETRIES = 1   # menulis config; jangan dikirim ulang otomatis

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        self._p = params or {}

    def execute(self) -> str:
        try:
            payload = build_payload(self._p)
        except ValueError as e:
            return f"NG:{e}"
        result = self.xfer(CmdId.USR_SET_SHIP_STATE, payload, timeout=5.0)
        if not result.valid and result.error != "ACK":
            return f"NG:SET_SHIP_STATE {result.error}"
        page = self.xfer(CmdId.EEPROM_PAGE_READ, bytes([62]))
        if not page.valid or len(page.payload) < 16:
            return f"NG:page 62 tidak terbaca ({page.error})"
        if page.payload[5] != COMMIT_MAGIC:
            return f"NG:ship state belum ter-commit (page 62 byte [5]=0x{page.payload[5]:02X}, harusnya 0x5A)"
        _log.debug("  ship state: %s", payload.hex(" "))
        return "OK:ship state ter-commit"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    _ok = dict(resolution=1, period=2, timezone=-5, msg_type=1, dr=2, tx_power=0,
               adr=0, dev_class=0, rx1_ms=1000)
    _b = build_payload(_ok)
    assert len(_b) == 12 and _b[2] == 0xFB and _b[8:] == (1000).to_bytes(4, "little")
    for bad in ({**_ok, "dr": 6}, {**_ok, "timezone": 15}, {k: v for k, v in _ok.items() if k != "adr"}):
        try:
            build_payload(bad)
            raise SystemExit("harus ditolak")
        except ValueError:
            pass
