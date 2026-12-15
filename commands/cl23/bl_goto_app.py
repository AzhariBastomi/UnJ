"""
commands/cl23/bl_goto_app.py — Bootloader → Lompat ke App (CMD BL 0x66)

Sebelum mengirim BL_GOTO_APP, script ini query OTA progress terlebih dahulu.
Jika image di flash belum lengkap (OTA terpotong di tengah), perintah jump
DITOLAK agar device tidak bootloop ke app yang tidak valid.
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

from commands.cl23.bl_tools import is_ota_image_complete

BOOT_REASON_NORMAL = 1
_NO_FRAME          = 0xFFFF
_CHUNK_SIZE        = 512


class BLGotoApp(CL23Command):

    # Jump/soft reset — jangan dikirim ulang otomatis kalau balasan hilang.
    RETRIES = 1

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        # skip_gate: HANYA untuk alur yang masuk BL dari App yang sedang jalan (SCP 5) tanpa SET_RDY/erase.
        # App terbukti valid (ia yang menjawab), jadi kursor ff ff + size terisi (mis. sesudah SCP 109) bukan OTA terpotong.
        # Validasi image tetap dilakukan device (NAK bila tidak lulus).
        self._skip_gate = bool(p.get("skip_gate", False))

    def execute(self) -> str:
        # ── Jump gate ──────────────────────────────────────────────────────
        # Query OTA progress dulu. Kalau image belum selesai, tolak jump
        # agar device tidak bootloop ke app yang tidak valid.
        prog = None if self._skip_gate else self.xfer(CmdId.BL_GET_OTA_PROGRESS, timeout=2.0, retries=3)
        if self._skip_gate:
            _log.warning("  [BLGotoApp] jump gate DILEWATI (skip_gate) - validasi image oleh device")
        elif prog.valid and len(prog.payload) >= 10:
            p        = prog.payload
            dev_size = int.from_bytes(p[0:4], "little")
            dev_last = int.from_bytes(p[8:10], "little")

            # Sama dengan SWM OtaActivateImage.py: size sudah dideklarasikan
            # (SET_RDY sudah erase region) tapi frame belum lengkap -> TOLAK.
            # Termasuk last_frame = 0xFFFF (region sudah dihapus, belum ada
            # frame sama sekali) — dulu kasus ini lolos dan bisa bikin brick.
            if 0 < dev_size < 0xFFFFFFFF and not is_ota_image_complete(dev_size, dev_last, _CHUNK_SIZE):
                frames_needed  = (dev_size + _CHUNK_SIZE - 1) // _CHUNK_SIZE
                frames_written = 0 if dev_last == _NO_FRAME else dev_last + 1
                msg = (
                    f"NG:REFUSE — OTA image belum selesai: "
                    f"frame {frames_written}/{frames_needed} ditulis "
                    f"(size={dev_size} B). "
                    f"Selesaikan upload dulu dengan BLWriteFirmware."
                )
                _log.warning("  [BLGotoApp] jump gate REFUSE: %s", msg)
                return msg

            _log.debug("  [BLGotoApp] jump gate OK — image lengkap atau EEPROM bersih")
        else:
            _log.debug(
                "  [BLGotoApp] OTA progress tidak tersedia (%s) — "
                "bootloader lama? Lanjut, validasi tetap berlaku di device.",
                prog.error
            )

        # ── Kirim BL_GOTO_APP ─────────────────────────────────────────────
        data   = BOOT_REASON_NORMAL.to_bytes(1, "little")
        result = self.xfer(CmdId.BL_GOTO_APP, data=data, timeout=5.0)
        if not result.valid and result.error != "ACK":
            if result.error == "NAK":
                return ("NG:NAK — device menolak BL_GOTO_APP: image di region tujuan "
                        "tidak lulus validasi, belum ada image yang di-stage (OTA "
                        "belum jalan), atau device silent mode. Tulis ulang region "
                        "dengan OTA lalu ulangi aktivasi.")
            return f"NG:{result.error}"
        _log.debug("  Bootloader → App OK")
        return "OK"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = BLGotoApp().execute()
    print(result)
    sm.disconnect_all()
