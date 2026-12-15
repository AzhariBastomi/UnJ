"""
commands/cl23/bl_write_firmware_v2.py — OTA Flash via IrDA (CL23 Bootloader) v2

Sama dengan bl_write_firmware.py tapi tambah resume support:
- Sebelum BL_SET_RDY, query BL_GET_OTA_PROGRESS (cmd 106)
- Jika device punya state OTA yang match (size + CRC), lanjut dari frame terakhir
- Jika tidak match atau tidak ada, mulai fresh (SET_RDY + semua chunk)

BL_GOTO_APP tidak dikirim dari sini — dihandle oleh step bl_goto_app tersendiri di flow OTA2.
progress_cb(float 0-100) dipanggil setiap chunk selesai dikirim.

Silent mode (baterai <~3V, app v1.38.0 / bl v1.4.0+): BL_SET_RDY / BL_FW_DATA
yang di-NAK dengan reason silent (lihat base.is_silent_hold) di-HOLD & di-retry
frame yang sama — bukan dihitung gagal — sampai flag silent hilang (polling
BL_GET_OTA_PROGRESS tiap 10 detik, budget 30 menit per run). Device tidak
menulis apa pun saat menolak begini, jadi aman diulang. Referensi: SWM
Src/OtaWriteFirmware.py (hold_for_voltage_recovery).
"""

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))

import os
import time
from crccheck.crc import Crc32Mpeg2
import logging
_log = logging.getLogger(__name__)

try:
    from commands.cl23.base import CL23Command, CmdId, is_silent_hold
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId, is_silent_hold

from commands.cl23.bl_tools import (read_fw, fw_max_size, check_fw_size, check_bl_crc_tag, check_bl_layout,
                                    check_app_for_bl_ota)

_NO_FRAME = 0xFFFF   # nilai last_frame_id jika belum ada frame yang tersimpan


class BLWriteFirmwareV2(CL23Command):

    RETRIES = 1   # retry per chunk/progress sudah diatur sendiri
    CHUNK_SIZE   = 512
    FILL_WITH_FF = False
    APP_MAX_SIZE = 1024 * 160   # 160 KB

    # Silent mode (undervoltage) — sama dengan SWM OtaWriteFirmware.py
    SILENT_HOLD_POLL_INTERVAL_SEC = 10
    SILENT_HOLD_MAX_SEC           = 30 * 60

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._fw_path      = p.get("fw_path", "")
        self._chunk_size   = p.get("chunk_size",   self.CHUNK_SIZE)
        self._fill_with_ff = p.get("fill_with_ff", self.FILL_WITH_FF)
        # "app" (default) atau "bl" — suite cl23_ota_bl di-set "bl" oleh loader
        self._region       = str(p.get("region", "app")).lower()
        # Override gate versi App untuk OTA region BL (hanya kalau sengaja).
        self._allow_old_app = bool(p.get("allow_old_app", False))
        self._progress_cb  = p.get("progress_cb",  None)
        # Uji FR01-07: berhenti sengaja setelah N frame terkirim (cursor resume tersimpan
        # di page 62). Return "OK:" supaya step dianggap lulus. None = transfer penuh.
        self._stop_after_frames = p.get("stop_after_frames")

    def _resolve_fw_path(self) -> str:
        if self._fw_path:
            return self._fw_path
        try:
            import json as _json
            _cfg_path = os.path.join(
                os.path.dirname(__file__), "config", "cl23_ota2.json"
            )
            with open(_cfg_path, encoding="utf-8") as f:
                cfg = _json.load(f)
            fw_ver = cfg.get("fw_version", "")
            if fw_ver and os.path.isabs(fw_ver):
                return fw_ver
            fw_dir = os.path.join(
                os.path.dirname(__file__), "..", "..", "firmware"
            )
            return os.path.join(fw_dir, fw_ver) if fw_ver else ""
        except Exception:
            return ""

    def execute(self) -> str:
        fw_path = self._resolve_fw_path()
        if not fw_path or not os.path.isfile(fw_path):
            return f"NG:File tidak ditemukan: {fw_path!r}"
        self._fw_path = fw_path

        size_err = check_fw_size(self._fw_path, self._region)
        if size_err:
            return size_err
        max_size = fw_max_size(self._region)

        if self._region == "bl":
            # Fail-closed sebelum erase: image BL harus bertag CRC valid, dan
            # App yang jalan harus >= v1.44.2 (lihat bl_tools).
            tag_err = check_bl_crc_tag(self._fw_path)
            if tag_err:
                return tag_err
            ver = self.xfer(CmdId.USR_GET_VER, timeout=2.0)
            if not self._allow_old_app and ver.valid and len(ver.payload) >= 3:
                old_err = check_app_for_bl_ota(tuple(ver.payload[:3]))
                if old_err:
                    return old_err
            # BL split (>= v2.0.0) cuma terima body 28 KiB; BL lama (migrasi)
            # butuh combined 32 KiB. Versi BL = cmd 12 byte 3..5 (bila ada).
            bl_ver = tuple(ver.payload[3:6]) if ver.valid and len(ver.payload) >= 6 else None
            try:
                img_len = len(read_fw(self._fw_path, "bl"))
            except ValueError as e:
                return str(e)
            layout_err = check_bl_layout(img_len, bl_ver)
            if layout_err:
                return layout_err
            max_size = min(max_size, img_len)

        fw_data = read_fw(self._fw_path, self._region)[:max_size]

        fw_size   = len(fw_data)
        crc_bytes = Crc32Mpeg2.calc(fw_data).to_bytes(4, "little")
        file_crc  = int.from_bytes(crc_bytes, "little")

        if self._fill_with_ff and fw_size < max_size:
            fw_data += b"\xff" * (max_size - fw_size)

        _log.debug("  FW: %s", os.path.basename(self._fw_path))
        _log.debug("  Size: %d B  CRC: %s", fw_size, crc_bytes.hex(" "))

        try:
            from controllers.keepalive import pause_global, resume_global
            _ka = True
        except ImportError:
            _ka = False

        if _ka:
            pause_global()
            _log.debug("  [BLWrite v2] keepalive paused")

        # Budget hold silent-mode dibagi satu run — rail yang flapping tidak
        # bisa memperpanjang wait lebih dari SILENT_HOLD_MAX_SEC total.
        self._hold_deadline = time.monotonic() + self.SILENT_HOLD_MAX_SEC

        try:
            total_frames = (fw_size + self._chunk_size - 1) // self._chunk_size

            # ── Resume check ──────────────────────────────────────────────────
            start_frame = 0
            # Region BL: device di App. App >= v1.44.2 menjawab cmd 106 dengan
            # record transfer BL (page 62), jadi resume juga berlaku di sini;
            # satu percobaan cukup (tidak menjawab = fresh).
            ok, dev_size, dev_crc, dev_last, dev_silent = self._get_ota_progress(
                retries=1 if self._region == "bl" else 4)

            if not ok:
                # Cmd 106 timeout — bootloader lama tidak support cmd 106,
                # atau koneksi belum stabil. Lanjut fresh transfer.
                _log.debug(
                    "  OTA progress timeout — bootloader tidak support cmd 106 "
                    "atau koneksi tidak stabil. Lanjut fresh transfer."
                )
                r_clr = self._bl_clear_ota()
                if r_clr != "OK":
                    _log.debug("  BL_OTA_CLEAR gagal (%s) — tetap lanjut fresh transfer", r_clr)
                r = self._bl_set_rdy(fw_size, crc_bytes)
                if r != "OK":
                    return r
                time.sleep(0.5)
            else:
                resume = (
                    dev_size == fw_size
                    and dev_crc  == file_crc
                    and dev_last != _NO_FRAME
                    and 0 <= dev_last < total_frames
                )
                if resume:
                    start_frame = dev_last + 1
                    _log.debug(
                        "  RESUME dari frame %d (device last=%d, size=%d, crc=0x%08X)",
                        start_frame, dev_last, dev_size, dev_crc
                    )
                    # Set progress bar ke posisi resume agar tidak terlihat
                    # mulai dari 0% padahal chunk sudah dikirim sebagian.
                    resume_pct = min((start_frame * self._chunk_size) / fw_size * 100, 99)
                    if self._progress_cb:
                        self._progress_cb(int(resume_pct))
                else:
                    # Cmd 106 berhasil tapi last_frame=0xFFFF atau size/CRC beda
                    # → clear metadata dulu, lalu erase flash dan mulai fresh
                    _log.debug(
                        "  FRESH TRANSFER — last_frame=%d size_match=%s crc_match=%s",
                        dev_last, dev_size == fw_size, dev_crc == file_crc
                    )
                    # Bersihkan metadata OTA lama sebelum erase — antisipasi sisa
                    # CRC/size dari sesi sebelumnya yang bisa bikin bootloader bingung
                    r_clr = self._bl_clear_ota()
                    if r_clr != "OK":
                        _log.debug("  BL_OTA_CLEAR gagal (%s) — tetap lanjut fresh transfer", r_clr)
                    r = self._bl_set_rdy(fw_size, crc_bytes)
                    if r != "OK":
                        return r
                    time.sleep(0.5)

            # Device bisa sudah silent sebelum frame pertama terkirim — hold di
            # sini dulu supaya pesannya "hold", bukan kegagalan frame.
            if dev_silent:
                if not self._hold_for_voltage_recovery(start_frame):
                    return "NG:SILENT_MODE — baterai tidak recover dalam 30 menit"

            # ── Kirim chunk ───────────────────────────────────────────────────
            r = self._bl_send_chunks(fw_data, start_frame=start_frame)
            if r != "OK":
                return r

            # BL_GOTO_APP dihandle oleh step bl_goto_app yang terpisah di flow OTA2
            return "OK"

        finally:
            if _ka:
                resume_global()
                _log.debug("  [BLWrite v2] keepalive resumed")

    # ── Internal ──────────────────────────────────────────────────────────────

    def _get_ota_progress(self, retries: int = 4, retry_delay: float = 0.8) -> tuple:
        """Query BL_GET_OTA_PROGRESS. Return (ok, fw_size, fw_crc, last_frame_id, silent).

        silent = flag silent-mode bootloader (byte ke-11 payload, baru di bl
        v1.4.0; bootloader lama kirim 10 byte -> False).
        Retry beberapa kali karena IrDA yang baru reconnect butuh waktu stabilisasi.
        """
        for attempt in range(retries):
            if attempt > 0:
                _log.debug("  OTA progress retry %d/%d ...", attempt + 1, retries - 1)
                time.sleep(retry_delay)
            result = self.xfer(CmdId.BL_GET_OTA_PROGRESS, timeout=2.0)
            if result.valid and len(result.payload) >= 10:
                p = result.payload
                fw_size    = int.from_bytes(p[0:4], "little")
                fw_crc     = int.from_bytes(p[4:8], "little")
                last_frame = int.from_bytes(p[8:10], "little")
                silent     = bool(p[10]) if len(p) > 10 else False
                _log.debug("  OTA progress: size=%d crc=0x%08X last_frame=%d silent=%s",
                           fw_size, fw_crc, last_frame, silent)
                return (True, fw_size, fw_crc, last_frame, silent)
            _log.debug(
                "  OTA progress attempt %d/%d: %s "
                "(kemungkinan: bootloader lama tidak support cmd 106, "
                "atau IrDA belum stabil)",
                attempt + 1, retries, result.error
            )
        _log.debug(
            "  OTA progress tidak tersedia setelah %d percobaan "
            "(cmd 106 selalu timeout). Kemungkinan penyebab: "
            "(1) bootloader lama belum support cmd 106, "
            "(2) device belum masuk mode Bootloader, "
            "(3) koneksi IrDA tidak stabil. Lanjut fresh transfer.",
            retries
        )
        return (False, 0, 0, _NO_FRAME, False)

    def _hold_for_voltage_recovery(self, frame_id: int) -> bool:
        """Hold transfer selagi device melaporkan silent mode (baterai <~3V).

        Polling BL_GET_OTA_PROGRESS tiap SILENT_HOLD_POLL_INTERVAL_SEC (device
        tidak menulis apa pun saat silent, jadi frame_id yang sama aman
        dikirim ulang setelah recover). Return True begitu flag silent hilang,
        False kalau self._hold_deadline (budget 30 menit, dibagi satu run)
        terlampaui. Referensi: SWM OtaWriteFirmware.hold_for_voltage_recovery().
        """
        _log.warning(
            "  [SILENT_MODE] baterai di bawah ~3V — hold OTA, frame %d akan "
            "dikirim ulang setelah baterai recover", frame_id
        )
        while time.monotonic() < self._hold_deadline:
            time.sleep(self.SILENT_HOLD_POLL_INTERVAL_SEC)
            if time.monotonic() >= self._hold_deadline:
                break
            ok, _, _, last, silent = self._get_ota_progress(retries=1)
            if not ok:
                _log.debug("  [SILENT_MODE] hold: OTA progress tidak terbaca, tetap menunggu")
                continue
            if not silent:
                _log.warning(
                    "  [SILENT_MODE] baterai recover (cursor frame %d) — lanjut frame %d",
                    last, frame_id
                )
                return True
            _log.debug(
                "  [SILENT_MODE] masih silent, sisa %.0f menit dari budget",
                (self._hold_deadline - time.monotonic()) / 60
            )
        _log.error(
            "  [SILENT_MODE] baterai tidak recover dalam %d menit — ABORT "
            "(frame %d belum terkirim, jalankan ulang untuk resume)",
            self.SILENT_HOLD_MAX_SEC // 60, frame_id
        )
        return False

    def _bl_clear_ota(self) -> str:
        """Kirim BL_OTA_CLEAR (cmd 107) untuk reset metadata OTA di EEPROM."""
        if self._region == "bl":
            # Sama: cmd 107 command bootloader. Di App mode balasannya tidak
            # bisa dipercaya, dan SET_RDY yang nyusul 0 ms sesudah ACK-nya bisa
            # hilang saat App masih sibuk nulis EEPROM. Lewati saja.
            _log.debug("  region=bl → skip BL_OTA_CLEAR (device di App mode)")
            return "OK"

        result = self.xfer(CmdId.BL_OTA_CLEAR, timeout=3.0)
        if not result.valid and result.error not in ("ACK",):
            _log.debug(
                "  BL_OTA_CLEAR (cmd 107) gagal: %s "
                "(kemungkinan: bootloader lama belum support cmd 107, "
                "atau koneksi IrDA tidak stabil — diabaikan, lanjut)",
                result.error
            )
            return f"NG:{result.error}"
        _log.debug("  BL_OTA_CLEAR → ACK — metadata OTA di EEPROM berhasil direset")
        return "OK"

    def _bl_set_rdy(self, fw_size: int, crc_bytes: bytes) -> str:
        data = fw_size.to_bytes(4, "little") + crc_bytes
        while True:
            result = self.xfer(CmdId.BL_SET_RDY, data, timeout=8.0)
            if is_silent_hold(result):
                if not self._hold_for_voltage_recovery(0):
                    return "NG:BL_SET_RDY SILENT_MODE — baterai tidak recover dalam 30 menit"
                continue
            break
        if not result.valid and result.error not in ("ACK",):
            return f"NG:BL_SET_RDY {result.error}"
        _log.debug("  BL_SET_RDY → ACK")
        return "OK"

    def _bl_send_chunks(self, fw_data: bytes, start_frame: int = 0,
                        chunk_retries: int = 2) -> str:
        total       = len(fw_data)
        chunk_size  = self._chunk_size
        i           = start_frame * chunk_size
        frame_id    = start_frame
        total_frames = (total + chunk_size - 1) // chunk_size

        if i >= total:
            # Semua frame sudah terkirim sebelumnya (last_frame = frame terakhir),
            # tapi BL_GOTO_APP belum sempat dipanggil. Langsung return OK agar
            # caller (execute) bisa lanjut ke BL_GOTO_APP.
            _log.debug("  Resume: semua %d frame sudah terkirim (offset %d >= size %d), skip transfer",
                       total_frames, i, total)
            if self._progress_cb:
                self._progress_cb(100)
            return "OK"

        sent_frames = 0
        while i < total:
            chunk     = fw_data[i: i + chunk_size]
            chunk_len = len(chunk)
            payload   = (
                frame_id.to_bytes(2, "little")
                + chunk_len.to_bytes(2, "little")
                + chunk
            )

            # Log sebelum kirim: frame ke-N dari total, byte offset
            _log.debug("  [TX] frame %d/%d  offset=%d-%d  (%dB)",
                       frame_id, total_frames - 1,
                       i, i + chunk_len - 1, chunk_len)

            # Kirim dengan retry per-frame. Silent-mode NAK di-hold & diulang
            # dengan frame id yang sama, TIDAK dihitung sebagai attempt gagal
            # (device tidak menulis apa pun saat menolak begini).
            result = None
            attempt = 0
            while True:
                if attempt > 0:
                    _log.debug("  [RETRY] frame %d — attempt %d/%d",
                               frame_id, attempt, chunk_retries)
                result = self.xfer(CmdId.BL_FW_DATA, payload, timeout=3.0)
                if is_silent_hold(result):
                    if not self._hold_for_voltage_recovery(frame_id):
                        return (f"NG:BL_FW_DATA frame={frame_id}/{total_frames - 1} "
                                f"SILENT_MODE — baterai tidak recover dalam 30 menit")
                    continue
                if result.valid or result.error in ("ACK",):
                    break
                attempt += 1
                if attempt > chunk_retries:
                    break

            if not result.valid and result.error not in ("ACK",):
                return f"NG:BL_FW_DATA frame={frame_id}/{total_frames - 1} {result.error}"

            i        += chunk_len
            frame_id += 1
            sent_frames += 1
            pct       = i / total * 100
            _log.debug("  [ACK] frame %d/%d  %.1f%%",
                       frame_id - 1, total_frames - 1, pct)

            if self._progress_cb:
                self._progress_cb(pct)

            stop = self._stop_after_frames
            if stop and sent_frames >= int(stop) and i < total:
                return (f"OK:putus sengaja setelah {sent_frames} frame "
                        f"(last_frame={frame_id - 1}, {pct:.1f}%) -- cursor resume tersimpan")

        _log.debug("  Semua %d frame terkirim", frame_id)
        return "OK"

