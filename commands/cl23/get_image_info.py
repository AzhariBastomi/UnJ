"""commands/cl23/get_image_info.py — Get Image Info (CMD 121 / 0x79)

Laporan read-only per region. RX payload 25 byte:
  [0]      count
  [1]      region=1 (App)  [2:5] versi  [5:9] size u32  [9:13] CRC u32
  [13]     region=2 (BL)   [14:17] versi [17:21] size u32 [21:25] tag u32
size=0 dan crc=0 = region belum tersertifikasi (metadata belum ditulis,
lihat write_image_meta / CMD 119). Tetap menjawab saat silent mode.
Params (opsional): app_version / bl_version ("1.45.0") -> NG kalau beda.
Referensi: SWM_Test_Scripts/Src/ScpProbe.py print_image_info(),
           docs/device_flows_sop.md §7.4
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

PAYLOAD_LEN = 25


def _region(d: bytes, o: int) -> dict:
    return {"version": f"{d[o]}.{d[o + 1]}.{d[o + 2]}",
            "size": int.from_bytes(d[o + 3:o + 7], "little"),
            "crc": int.from_bytes(d[o + 7:o + 11], "little")}


def parse(d: bytes) -> dict:
    return {"app": _region(d, 2), "bl": _region(d, 14)}


def _fmt(name: str, r: dict, crc_name: str) -> str:
    if r["size"] == 0 and r["crc"] == 0:
        return f"{name}: v{r['version']}, tidak tersertifikasi"
    return f"{name}: v{r['version']}, {r['size']} B, {crc_name} 0x{r['crc']:08X}"


class GetImageInfo(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._app_version = p.get("app_version")
        self._bl_version = p.get("bl_version")

    def execute(self) -> str:
        result = self.xfer(CmdId.GET_IMAGE_INFO)
        if not result.valid:
            return f"NG:{result.error} (cmd 121 hanya ada di App firmware baru)"
        if len(result.payload) < PAYLOAD_LEN:
            return f"NG:payload pendek ({len(result.payload)} B, harusnya {PAYLOAD_LEN})"
        i = parse(result.payload)
        text = _fmt("App", i["app"], "CRC") + "\n" + _fmt("Bootloader", i["bl"], "tag")
        for name, want, got in (("App", self._app_version, i["app"]["version"]),
                                ("Bootloader", self._bl_version, i["bl"]["version"])):
            if want and str(want).lstrip("v") != got:
                return f"NG:{name} v{got} != v{str(want).lstrip('v')}\n{text}"
        _log.debug("  %s", text.replace("\n", " | "))
        return f"OK:{text}"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    _d = (bytes([2, 1, 1, 45, 0]) + (116536).to_bytes(4, "little") + (0xEEDEF56D).to_bytes(4, "little")
          + bytes([2, 1, 6, 1]) + (32768).to_bytes(4, "little") + (0x5C101341).to_bytes(4, "little"))
    assert len(_d) == PAYLOAD_LEN
    _i = parse(_d)
    assert _i["app"] == {"version": "1.45.0", "size": 116536, "crc": 0xEEDEF56D}
    assert _i["bl"] == {"version": "1.6.1", "size": 32768, "crc": 0x5C101341}
    assert "tidak tersertifikasi" in _fmt("App", {"version": "1.0.0", "size": 0, "crc": 0}, "CRC")
