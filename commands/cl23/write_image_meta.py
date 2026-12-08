"""commands/cl23/write_image_meta.py — Write Image Metadata (CMD 119 / 0x77)

Menulis metadata image App ke EEPROM page 59 (size + CRC + versi BL) setelah
unit diprogram lewat SWD/ST-Link, supaya boot gate bootloader mengenali App
yang sudah ada di flash. Dipakai lini produksi (SWM StationRunner ST-30);
BUKAN bagian alur OTA (OTA menulis page 59 sendiri lewat BL_SET_RDY).

TX 11 byte: [u32 size][u32 crc][bl_major][bl_minor][bl_patch]
  size = ukuran SELURUH file .bin App (termasuk 4 byte tag CRC di ujungnya)
  crc  = CRC-32/MPEG-2 atas SELURUH file itu, tag ikut dihitung.
  BUKAN CRC isi tanpa tag (angka yang dicetak ci/fw_crc.py --verify dan
  `crc` di manifest.json): SWM docs/device_flows_sop.md §2 mengukur di
  hardware 2026-12-02 — CRC isi membuat boot berikutnya tertahan di
  bootloader (cmd 12 balas 0xE5, hanya OTA region App yang memulihkan).
  Nilai yang benar sama dengan `package.app.crc` / `ota_size` di manifest.

Params:
  fw_path     path .bin App atau paket .pkg (wajib). Harus bertag CRC valid, kalau tidak NG
              sebelum apa pun dikirim.
  bl_version  "1.6.1" (opsional). Default: dibaca dari device lewat cmd 12.
Verifikasi sesudah ACK: page 59 tidak kosong dan page 62 byte [6] == 0x5A
(metadata ter-commit), sama dengan StationRunner.st30().
Referensi: SWM_Test_Scripts/Src/StationRunner.py (_write_image_meta, st30)
"""
import logging
import os
_log = logging.getLogger(__name__)
from crccheck.crc import Crc32Mpeg2
try:
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.bl_tools import parse_pkg
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.bl_tools import parse_pkg

APP_MAX_SIZE = 1024 * 160
COMMIT_MAGIC = 0x5A
PAGE_MAP = {"image": 59, "flags": 62}


def build_payload(data: bytes, bl_version: tuple) -> bytes:
    """Payload cmd 119 dari isi file App. ValueError kalau file tidak bertag."""
    if not 4 < len(data) <= APP_MAX_SIZE:
        raise ValueError(f"ukuran file {len(data)} B di luar 5..{APP_MAX_SIZE}")
    tag = int.from_bytes(data[-4:], "little")
    if Crc32Mpeg2.calc(data[:-4]) != tag:
        raise ValueError("tag CRC di 4 byte terakhir file tidak cocok dengan isinya "
                         "(bukan image App bertag, atau file rusak)")
    return (len(data).to_bytes(4, "little") + Crc32Mpeg2.calc(data).to_bytes(4, "little")
            + bytes(bl_version))


def parse_version(text: str) -> tuple:
    parts = [int(x) for x in str(text).lstrip("v").split(".")]
    if len(parts) != 3 or any(not 0 <= x <= 255 for x in parts):
        raise ValueError(f"versi harus MAJ.MIN.REV, dapat {text!r}")
    return tuple(parts)


class WriteImageMeta(CL23Command):
    RETRIES = 1   # menulis EEPROM; jangan dikirim ulang otomatis

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._fw_path = p.get("fw_path", "")
        self._bl_version = p.get("bl_version")

    def _read_page(self, page: int):
        r = self.xfer(CmdId.EEPROM_PAGE_READ, bytes([page]))
        return r.payload[:16] if r.valid and len(r.payload) >= 16 else None

    def execute(self) -> str:
        if not self._fw_path or not os.path.isfile(self._fw_path):
            return f"NG:file App tidak ditemukan: {self._fw_path!r}"
        try:
            if self._fw_path.lower().endswith(".pkg"):
                with open(self._fw_path, "rb") as f:
                    pkg = parse_pkg(f.read())
                data = pkg["app"]
                if not self._bl_version:
                    self._bl_version = ".".join(map(str, pkg["bl_version"]))
            else:
                with open(self._fw_path, "rb") as f:
                    data = f.read()
            if self._bl_version:
                bl = parse_version(self._bl_version)
            else:
                v = self.xfer(CmdId.USR_GET_VER)
                if not v.valid or len(v.payload) < 6:
                    return f"NG:versi BL tidak terbaca dari device ({v.error})"
                bl = tuple(v.payload[3:6])
            payload = build_payload(data, bl)
        except (OSError, ValueError) as e:
            return f"NG:{e}"

        result = self.xfer(CmdId.WRITE_IMAGE_META, payload, timeout=5.0)
        if not result.valid and result.error != "ACK":
            return f"NG:WRITE_IMAGE_META {result.error}"

        page59 = self._read_page(PAGE_MAP["image"])
        if page59 is None or not any(page59) or all(b == 0xFF for b in page59):
            return "NG:page 59 kosong setelah cmd 119"
        page62 = self._read_page(PAGE_MAP["flags"])
        if page62 is None or page62[6] != COMMIT_MAGIC:
            return "NG:metadata image belum ter-commit (page 62 byte [6] != 0x5A)"
        size = int.from_bytes(payload[0:4], "little")
        crc = int.from_bytes(payload[4:8], "little")
        _log.debug("  image meta: %d B crc 0x%08X bl %s", size, crc, bl)
        return (f"OK:image meta ter-commit — {os.path.basename(self._fw_path)}, "
                f"{size} B, CRC 0x{crc:08X}, BL v{bl[0]}.{bl[1]}.{bl[2]}")


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    _body = bytes(range(200))
    _img = _body + Crc32Mpeg2.calc(_body).to_bytes(4, "little")
    _p = build_payload(_img, (1, 6, 1))
    assert len(_p) == 11 and int.from_bytes(_p[:4], "little") == len(_img)
    assert int.from_bytes(_p[4:8], "little") == Crc32Mpeg2.calc(_img)   # seluruh file
    assert int.from_bytes(_p[4:8], "little") != Crc32Mpeg2.calc(_body)  # bukan isi saja
    assert _p[8:] == bytes([1, 6, 1])
    try:
        build_payload(_body + b"\x00\x00\x00\x00", (1, 6, 1))
        raise SystemExit("file tak bertag harus ditolak")
    except ValueError:
        pass
    assert parse_version("v1.6.1") == (1, 6, 1)
