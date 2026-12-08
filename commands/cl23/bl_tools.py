"""
commands/cl23/bl_tools.py — Helper OTA untuk CL23 Bootloader

Berisi fungsi-fungsi reusable untuk:
- Query OTA progress dari device (cmd 106)
- Cek apakah OTA image sudah lengkap

Digunakan oleh: bl_write_firmware_v2.py, bl_goto_app.py, bl_clear_ota.py
"""

import logging
import os
import struct
from crccheck.crc import Crc32Mpeg2
_log = logging.getLogger(__name__)

# Batas ukuran image OTA per region — sama dengan SWM Lib/Env.py
# (AppConstants.FW_APP_MAX_SIZE / FW_BOOTLOADER_MAX_SIZE).
APP_MAX_SIZE = 1024 * 160   # 160 KB
BL_MAX_SIZE  = 1024 * 32    # 32 KB


# ── Paket unified SWMPKG01 (.pkg) ────────────────────────────────────────────
# Header 64 B + payload (BL 32 KiB, lalu App + tag CRC) = isi file *_joined.bin.
# Layout (little-endian), dicocokkan ke BL_v1.6.1_App_v1.45.0.pkg + manifest:
#   0 magic "SWMPKG01" | 8 hdr_len(64) | 10 pkg_ver | 11 board_rev
#   12 app ver(3) | 16 app_size u32 | 20 app_crc u32 (CRC seluruh region app)
#   24 bl ver(3) | 28 bl_size u32 | 32 bl_tag u32 | 36 payload_size u32 | 40 payload_crc u32
PKG_MAGIC  = b"SWMPKG01"
PKG_HEADER = 64


def parse_pkg(data: bytes) -> dict:
    """Parse + verifikasi header .pkg (magic, panjang, CRC payload/region).
    Raise ValueError (pesan siap tampil). Referensi: SWM ci/fw_package.py."""
    if len(data) < PKG_HEADER or data[:8] != PKG_MAGIC:
        raise ValueError("bukan paket SWMPKG01 (magic salah)")
    if data[8] != PKG_HEADER:
        raise ValueError(f"panjang header paket {data[8]} != {PKG_HEADER}")
    u32 = lambda o: struct.unpack_from("<I", data, o)[0]
    h = {"board_rev": data[11], "app_version": tuple(data[12:15]), "app_size": u32(16),
         "app_crc": u32(20), "bl_version": tuple(data[24:27]), "bl_size": u32(28),
         "bl_tag": u32(32), "payload_size": u32(36), "payload_crc": u32(40)}
    payload = data[PKG_HEADER:]
    if len(payload) != h["payload_size"] or h["bl_size"] != BL_MAX_SIZE \
            or h["bl_size"] + h["app_size"] != len(payload):
        raise ValueError("ukuran payload paket tidak konsisten dengan header")
    if Crc32Mpeg2.calc(payload) != h["payload_crc"]:
        raise ValueError("CRC payload paket salah (file rusak?)")
    if Crc32Mpeg2.calc(payload[h["bl_size"]:]) != h["app_crc"]:
        raise ValueError("CRC region App di paket tidak cocok header")
    if int.from_bytes(payload[h["bl_size"] - 4:h["bl_size"]], "little") != h["bl_tag"]:
        raise ValueError("tag CRC region BL di paket tidak cocok header")
    h["bl"], h["app"] = payload[:h["bl_size"]], payload[h["bl_size"]:]
    return h


def read_fw(fw_path: str, region: str = "app") -> bytes:
    """Isi image untuk region: .pkg -> region dari paket (terverifikasi),
    selain itu isi file apa adanya. Raise ValueError (pesan NG:...)."""
    with open(fw_path, "rb") as f:
        data = f.read()
    if os.path.splitext(fw_path)[1].lower() != ".pkg":
        return data
    try:
        h = parse_pkg(data)
    except ValueError as e:
        raise ValueError(f"NG:{os.path.basename(fw_path)}: {e}")
    return h["bl"] if str(region).lower() == "bl" else h["app"]


def fw_max_size(region: str) -> int:
    """Batas ukuran image untuk region OTA ("app" / "bl")."""
    return BL_MAX_SIZE if str(region or "app").lower() == "bl" else APP_MAX_SIZE


def check_fw_size(fw_path: str, region: str) -> "str | None":
    """Tolak file yang lebih besar dari batas region (mis. file App dipilih
    di suite OTA Bootloader). Return pesan NG, atau None kalau aman.
    Dulu file dipotong diam-diam ke 160 KB tanpa peringatan."""
    try:
        size = len(read_fw(fw_path, region))
    except ValueError as e:
        return str(e)
    limit = fw_max_size(region)
    if size > limit:
        reg = "BOOTLOADER" if limit == BL_MAX_SIZE else "APP"
        return (f"NG:{os.path.basename(fw_path)} = {size} B melebihi batas region "
                f"{reg} ({limit} B) — salah pilih file firmware?")
    return None

def check_bl_crc_tag(fw_path: str) -> "str | None":
    """Tolak image Bootloader yang tag CRC-nya hilang / salah. Return pesan NG
    atau None kalau aman.

    Image BL harus utuh 32 KB dengan tag CRC-32/MPEG-2 (isi 32764 B) di 4 byte
    terakhir (ci/fw_crc.py --bootloader). Bootloader memeriksa tag yang sama
    sebelum lompat ke App, jadi image tanpa tag / basi membuat unit tertahan
    di bootloader. Dicek SEBELUM erase (cmd 100), jadi App tetap utuh.
    Referensi: SWM OtaWriteFirmware.verify_bl_crc_tag().
    """
    try:
        data = read_fw(fw_path, "bl")
    except ValueError as e:
        return str(e)
    name = os.path.basename(fw_path)
    if len(data) != BL_MAX_SIZE:
        return (f"NG:{name} = {len(data)} B, bukan image region Bootloader "
                f"{BL_MAX_SIZE} B — tag CRC tidak ada di ujung region. "
                "Belum ada yang dihapus.")
    tag = int.from_bytes(data[-4:], "little")
    crc = Crc32Mpeg2.calc(data[:-4])
    if tag != crc:
        return (f"NG:{name} tag CRC 0x{tag:08X} != CRC isi 0x{crc:08X}. "
                "Bootloader memeriksa tag ini sebelum lompat ke App — image ini "
                "membuat unit tertahan di bootloader. Belum ada yang dihapus.")
    return None


# App < v1.44.2 menulis size/CRC bootloader ke EEPROM page 59 (milik region App)
# saat erase region BL; boot gate lalu menolak App yang utuh dan unit tertahan
# di bootloader. v1.44.2+ menyimpannya di page 62 [7:15].
# Referensi: SWM docs/device_flows_sop.md §7 intro.
MIN_APP_FOR_BL_OTA = (1, 44, 2)


def check_app_for_bl_ota(app_version: tuple) -> "str | None":
    """Pesan NG kalau App yang sedang jalan terlalu lama untuk OTA region BL."""
    if tuple(app_version) >= MIN_APP_FOR_BL_OTA:
        return None
    need = ".".join(map(str, MIN_APP_FOR_BL_OTA))
    have = ".".join(map(str, app_version))
    return (f"NG:App v{have} < v{need}: OTA region Bootloader dari App ini merusak "
            "record App (page 59) dan unit tertahan di bootloader. Update App "
            f"dulu (suite OTA App), baru OTA Bootloader.")


_NO_FRAME   = 0xFFFF   # sentinel: belum ada frame yang tersimpan di EEPROM
_CHUNK_SIZE = 512      # ukuran per frame OTA (harus sama dengan BLWriteFirmwareV2.CHUNK_SIZE)

try:
    from commands.cl23.base import CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    from commands.cl23.base import CmdId


def get_ota_progress(cmd_obj, timeout: float = 2.0) -> tuple:
    """Query BL_GET_OTA_PROGRESS (cmd 106) ke device.

    Args:
        cmd_obj: instance CL23Command (atau subclass) yang sudah terhubung.
        timeout: timeout per percobaan (detik).

    Returns:
        (ok, fw_size, fw_crc, last_frame_id, silent)
        - ok=True  → query berhasil, nilai lain valid
        - ok=False → timeout / payload terlalu pendek, nilai lain = 0 / NO_FRAME / False
        - silent   → flag silent-mode bootloader (byte ke-11, baru di bl v1.4.0;
          bootloader lama kirim 10 byte -> False). Referensi: SWM Lib/BLTools.py.
    """
    result = cmd_obj.xfer(CmdId.BL_GET_OTA_PROGRESS, timeout=timeout)
    if result.valid and len(result.payload) >= 10:
        p          = result.payload
        fw_size    = int.from_bytes(p[0:4], "little")
        fw_crc     = int.from_bytes(p[4:8], "little")
        last_frame = int.from_bytes(p[8:10], "little")
        silent     = bool(p[10]) if len(p) > 10 else False
        _log.debug("  [OTA progress] size=%d crc=0x%08X last_frame=%d silent=%s",
                   fw_size, fw_crc, last_frame, silent)
        return (True, fw_size, fw_crc, last_frame, silent)

    _log.debug("  [OTA progress] gagal: %s", result.error)
    return (False, 0, 0, _NO_FRAME, False)


def is_ota_image_complete(fw_size: int, last_frame_id: int,
                          chunk_size: int = _CHUNK_SIZE) -> bool:
    """True jika semua frame OTA sudah tertulis di flash.

    Mirrors logika bootloader boot_is_app_image_valid():
    last_frame_id adalah frame terakhir yang berhasil diprogram secara berurutan,
    sehingga (last_frame_id + 1) * chunk_size harus mencakup fw_size.

    NO_FRAME (0xFFFF) berarti belum ada frame yang ditulis setelah erase.
    """
    if fw_size <= 0 or fw_size >= 0xFFFFFFFF:
        return False
    if last_frame_id == _NO_FRAME:
        return False
    frames_written = last_frame_id + 1
    frames_needed  = (fw_size + chunk_size - 1) // chunk_size
    return frames_written >= frames_needed
