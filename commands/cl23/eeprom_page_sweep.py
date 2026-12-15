"""
commands/cl23/eeprom_page_sweep.py — EEPROM Page Sweep/Read (CMD 110)

Baca isi page EEPROM ZD24C08A (64 page x 16 byte) via IrDA. Dipakai untuk
verifikasi manual isi EEPROM, dan khususnya untuk memvalidasi hasil
factory_outgoing_reset.py (params expect_wipe=true): page yang seharusnya
di-wipe (0x00) vs page yang harus tetap terisi setelah reset.

TX: 1 byte page id (0..63)
RX payload: 16 byte isi page mentah. NAK/timeout = page id di luar jangkauan
atau bus I2C internal device gagal (dilaporkan READ-FAIL).

Params:
  page         int   baca satu page saja (0..63). Default: sweep semua 64 page.
  expect_wipe  bool  judge tiap page terhadap state pasca factory-outgoing
                      reset (SCP 109) — page WIPE_EXPECT_ZERO harus 0x00,
                      page PRESERVED harus TIDAK all-zero. Khusus page 56,
                      yang dinilai hanya record sesi [4:16]; [0:4] (energy
                      milik App) memang di-nol-kan oleh cmd 109 dan
                      ditampilkan apa adanya. Page 62 dinilai: cursor OTA
                      FF FF (bukan 00 00). Page 57 ditulis ulang tiap boot,
                      tidak dituntut 0x00. Jalankan SETELAH
                      factory_outgoing_reset + device selesai soft-reset,
                      selagi ada di image App (command hanya terdaftar di
                      build App).

Referensi: SWM_Test_Scripts/Src/EepromPageSweep.py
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

EEPROM_TOTAL_PAGES = 64
PAGE_SIZE = 16

# Page yang di-wipe (0x00) oleh SCP 109 dan TIDAK ditulis ulang sesudahnya.
# Page 28 ikut daftar SWM EepromPageSweep.py (backup_factory_outgoing_wipe()
# meng-nol-kan 0..23, 28, 54, 55, 57, 60, 61, 62). Page 62 punya aturan
# sendiri (PAGE62_*) — lihat bawah.
# Page 57 TIDAK di sini: ditulis ulang tiap boot (lihat REWRITTEN_PAGES).
WIPE_EXPECT_ZERO_PAGES = set(list(range(0, 24)) + [28, 54, 55, 61])

# Page 62 (OTA progress + flag): app v1.44.x+ menaruh byte commit di sini.
#   [0:2] cursor OTA  [2] latch silent 0xA5  [3] flag latch
#   [4] wipe ter-commit 0x5A  [5] ship state ter-commit 0x5A
#   [6] image meta ter-commit 0x5A  [7:11] size BL  [11:15] CRC BL  [15] cadangan
# Sesudah SCP 109 (app v2.0.0, SWM EepromPageSweep.py + factory_outgoing_reset
# .feature): cursor [0:2] = FF FF (sentinel BOOT_OTA_NO_FRAME). Cursor 00 00
# BUKAN sentinel — bootloader membaca App utuh sebagai OTA tak lengkap dan
# unit tertahan di bootloader. Sisa page 0x00; byte [4] boleh 0x5A (identity
# marker di-assert ulang untuk unit ber-SN) atau 0x00 (firmware lama).
PAGE62 = 62
PAGE62_CURSOR_SENTINEL = b"\xff\xff"
PAGE62_WIPE_MARK_OFFSET = 4
PAGE62_WIPE_MARK = 0x5A
# Page yang ditulis ulang oleh reset itu sendiri, atau oleh task init di boot
# berikutnya (non-zero sesudahnya). Page 57 (radio cfg) ditulis ulang dari
# default RAM di setiap boot (calestek_task.c backup_write_lora_radio_config),
# yaitu sesudah reboot cmd 109 — jadi TIDAK boleh dituntut 0x00.
REWRITTEN_PAGES = {57, 60, 63}
# Page yang harus tetap utuh (tidak disentuh sama sekali).
PRESERVED_PAGES = {56, 58, 59}

# Page 56 dimiliki dua pihak: [0:4] = energy milik App (DI-NOL-KAN oleh SCP 109),
# [4:16] = record sesi Bootloader (harus selamat). Verifikasi wipe hanya boleh
# menilai [4:16]; menilai seluruh 16 byte bisa lolos/gagal palsu.
# Referensi: SWM_Test_Scripts/docs/factory_outgoing_reset.feature:133-141,268
PAGE56_RECORD_OFFSET = 4

# Page key (54 AppKey, 55 NwkKey): cmd 110 hanya membalas kalau page kosong
# (seragam 0x00/0xFF); record key terisi di-NAK. NAK di sini = "protected",
# asal page kontrol 57 terbaca — kalau tidak, itu memang gangguan bus I2C.
PROTECTED_PAGES = {54, 55}
CONTROL_PAGE = 57


def _fmt(data: bytes) -> str:
    return " ".join(f"{b:02x}" for b in data)


def page62_wiped(data: bytes) -> bool:
    """Page 62 pasca SCP 109: cursor FF FF, sisanya 0x00 (byte [4] boleh 0x5A)."""
    return (data[:2] == PAGE62_CURSOR_SENTINEL
            and all(b == 0 for i, b in enumerate(data)
                    if i >= 2 and i != PAGE62_WIPE_MARK_OFFSET)
            and data[PAGE62_WIPE_MARK_OFFSET] in (0, PAGE62_WIPE_MARK))


class EepromPageSweep(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._page = p.get("page")
        self._expect_wipe = bool(p.get("expect_wipe", False))
        # page 62 saja: "set" = kursor OTA harus terisi (bukan ff ff), "sentinel" = harus ff ff
        self._cursor = p.get("expect_cursor")
        # page non-62: "zero" = harus 00 semua, "nonzero" = harus berisi data
        self._data = p.get("expect_data")
        # page 63 saja: "join_set" = JoinEUI [8:16] non-nol, "join_default" = JoinEUI nol + DevEUI [0:8] terisi
        self._eui = p.get("expect_eui")
        # page 62 saja: byte [6] harus 0x5A (image meta committed, OTA-01); NG bila 0x00
        self._meta = bool(p.get("expect_meta_committed", False))

    def read_page(self, page_id: int):
        result = self.xfer(CmdId.EEPROM_PAGE_READ, bytes([page_id]))
        if not result.valid or len(result.payload) < PAGE_SIZE:
            return None
        return result.payload[:PAGE_SIZE]

    def execute(self) -> str:
        if self._page is not None:
            return self._dump_page(int(self._page))
        return self._sweep(0, EEPROM_TOTAL_PAGES - 1, self._expect_wipe)

    def _dump_page(self, page_id: int) -> str:
        if not (0 <= page_id <= EEPROM_TOTAL_PAGES - 1):
            return f"NG:page id harus di [0, {EEPROM_TOTAL_PAGES - 1}]"
        data = self.read_page(page_id)
        if data is None:
            return f"NG:page {page_id} {self._read_fail_note(page_id)}"
        if self._cursor and page_id == PAGE62:
            is_ff = data[0:2] == b"\xff\xff"
            if self._cursor == "set" and is_ff:
                return f"NG:kursor OTA masih ff ff - tidak ada frame tersimpan (transfer tidak jalan). page 62: {_fmt(data)}"
            if self._cursor == "sentinel" and not is_ff:
                return f"NG:kursor OTA bukan ff ff. page 62: {_fmt(data)}"
        if self._meta and page_id == PAGE62 and data[6] != 0x5A:
            return f"NG:page 62 byte[6] = 0x{data[6]:02x}, seharusnya 0x5a (image meta belum di-commit). page 62: {_fmt(data)}"
        if self._eui and page_id == 63:
            dev, join = data[0:8], data[8:16]
            if self._eui == "join_set" and not any(join):
                return f"NG:JoinEUI masih nol - seed JoinEUI tidak tersimpan. page 63: {_fmt(data)}"
            if self._eui == "join_default" and (any(join) or not any(dev)):
                return f"NG:setelah reset JoinEUI harus default (nol) dan DevEUI tetap terisi. page 63: {_fmt(data)}"
        if self._data == "zero" and any(data):
            return f"NG:page {page_id} harus nol semua. isi: {_fmt(data)}"
        if self._data == "nonzero" and not any(data):
            return f"NG:page {page_id} masih nol - seed/data tidak tersimpan. isi: {_fmt(data)}"
        return f"OK:page {page_id}: {_fmt(data)}"

    def _sweep(self, start: int, end: int, expect_wipe: bool) -> str:
        lines = []
        wipe_failed = False

        for page_id in range(start, end + 1):
            data = self.read_page(page_id)
            if data is None:
                lines.append(f"page {page_id:3d}: {self._read_fail_note(page_id)}")
                if expect_wipe and page_id in (WIPE_EXPECT_ZERO_PAGES | PRESERVED_PAGES | {PAGE62}):
                    wipe_failed = True
                continue

            verdict = ""
            if expect_wipe:
                if page_id == PAGE62:
                    ok = page62_wiped(data)
                    verdict = ("cursor-sentinel [OK]" if ok else
                               f"cursor-sentinel [FAIL] {_fmt(data[:2])}")
                    wipe_failed = wipe_failed or not ok
                elif page_id in WIPE_EXPECT_ZERO_PAGES:
                    ok = all(b == 0 for b in data)
                    verdict = "zero-expect [OK]" if ok else "zero-expect [FAIL]"
                    wipe_failed = wipe_failed or not ok
                elif page_id in REWRITTEN_PAGES:
                    verdict = "rewritten (info)"
                elif page_id == 56:
                    # Judge HANYA record sesi [4:16] — [0:4] (energy) memang
                    # di-nol-kan oleh cmd 109, bukan tanda wipe gagal.
                    record = data[PAGE56_RECORD_OFFSET:]
                    ok = any(b != 0 for b in record)
                    energy = int.from_bytes(data[:PAGE56_RECORD_OFFSET], "little")
                    verdict = (f"preserved record [{'kept' if ok else 'LOST!'}] "
                               f"energy={energy}")
                    wipe_failed = wipe_failed or not ok
                elif page_id in PRESERVED_PAGES:
                    ok = any(b != 0 for b in data)
                    verdict = "preserved [kept]" if ok else "preserved [LOST!]"
                    wipe_failed = wipe_failed or not ok

            lines.append(f"page {page_id:3d}: {_fmt(data)}  {verdict}".rstrip())

        detail = "\n".join(lines)
        _log.debug("  EEPROM sweep %d..%d done (expect_wipe=%s)", start, end, expect_wipe)

        if expect_wipe:
            if wipe_failed:
                return f"NG:EEPROM wipe state tidak sesuai factory-outgoing reset\n{detail}"
            return f"OK:EEPROM wipe state sesuai factory-outgoing reset\n{detail}"

        return f"OK:sweep {start}..{end} selesai\n{detail}"

    def _read_fail_note(self, page_id: int) -> str:
        if page_id in PROTECTED_PAGES and self.read_page(CONTROL_PAGE) is not None:
            return "protected (key terisi) -> NAK"
        return "READ-FAIL (NAK/timeout)"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    ff = b"\xff\xff"
    assert page62_wiped(ff + bytes(14)) and page62_wiped(ff + bytes(2) + b"\x5a" + bytes(11))
    assert not page62_wiped(bytes(16))                           # cursor 0000 bukan sentinel
    assert not page62_wiped(ff + bytes(3) + b"\x5a" + bytes(10))  # [5] ship commit tersisa
    assert not page62_wiped(ff + bytes(2) + b"\x01" + bytes(11))  # [4] bukan 0x00/0x5A
    assert not page62_wiped(b"\x3f\x00" + bytes(14))             # cursor OTA tersisa
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = EepromPageSweep(params={"expect_wipe": True}).execute()
    print(result)
    sm.disconnect_all()
