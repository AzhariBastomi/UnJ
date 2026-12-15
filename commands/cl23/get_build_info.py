"""commands/cl23/get_build_info.py — Get Build Info (CMD 120 / 0x78)

RX payload 2 byte: [board_rev][image_kind]. image_kind 1 = image factory
(lini produksi), 0 = release/debug, 2 = App migrasi (app v2.0.0 yang masih
menulis Bootloader combined 32 KiB; BL split v2.0.0+ memakai body 28 KiB). Hanya ada di build App (bootloader tidak
punya cmd 120); tetap menjawab saat silent mode.
Params (opsional): board_rev -> NG kalau board rev device beda;
                   image_kind -> NG kalau jenis image beda (0/1/2).
Referensi: SWM_Test_Scripts/Src/ScpProbe.py (get_build_info),
           StationRunner.py _assert_build_info()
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


KIND_NAMES = {0: "release/debug", 1: "factory", 2: "migration"}


def parse(d: bytes) -> dict:
    return {"board_rev": d[0], "image_kind": d[1]}


class GetBuildInfo(CL23Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._board_rev = p.get("board_rev")
        self._image_kind = p.get("image_kind")

    def execute(self) -> str:
        result = self.xfer(CmdId.GET_BUILD_INFO)
        if not result.valid:
            return f"NG:{result.error} (cmd 120 hanya ada di App firmware baru)"
        if len(result.payload) < 2:
            return f"NG:payload pendek ({len(result.payload)} B, harusnya 2)"
        i = parse(result.payload)
        kind = KIND_NAMES.get(i["image_kind"], f"unknown({i['image_kind']})")
        brief = f"Board rev {i['board_rev']} | image {kind}"
        if self._board_rev is not None and i["board_rev"] != int(self._board_rev):
            return f"NG:board rev {i['board_rev']} != {int(self._board_rev)} | {brief}"
        if self._image_kind is not None and i["image_kind"] != int(self._image_kind):
            return f"NG:image_kind {i['image_kind']} != {int(self._image_kind)} | {brief}"
        _log.debug("  %s", brief)
        return f"OK:{brief}"


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert parse(bytes([2, 1])) == {"board_rev": 2, "image_kind": 1}
    assert KIND_NAMES[2] == "migration"
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(GetBuildInfo().execute())
    sm.disconnect_all()
