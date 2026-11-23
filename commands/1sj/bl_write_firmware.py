"""
commands/1sj/bl_write_firmware.py - OTA app lewat bootloader 1SJ (CMD 100 + 101).

Alur sama dengan LcuOtaUpdate.py (1sj-lcu), aktivasi (CMD 102) dipisah ke step bl_goto_app:
  BL_GET_INFO   cek write base 0x08008000 & kemampuan verifikasi tanda tangan
  BL_SET_RDY    hapus region app (1280 page, beberapa detik) + daftar {size, crc32, version}
  BL_FW_DATA    kirim header 0x200 + body, frame 512 B, alamat = 0x08008000 + frame_id*512

Image WAJIB L4MPUv*.bin berheader (0x200): frame 0 = header, frame 1+ = body di 0x08008200.
size/crc di BL_SET_RDY = body (CRC-32/ISO-HDLC = binascii.crc32), BUKAN CRC frame (MPEG-2).
BL_SET_RDY payload 12 B: size(4 LE) + crc(4 LE) + version(4 = header[0:4]); firmware
NAK kalau bukan 12 B. (LcuOtaUpdate.py mengirim version 3 B dan melewati frame yang gagal;
di sini 4 B dan frame yang gagal diulang, bukan dilewati.)
Tanpa resume: bootloader tidak punya progress/clear; upload terputus diulang dari awal.

params: fw_path (wajib), progress_cb (opsional, 0-100).
"""

import binascii
import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
_b = importlib.import_module("commands.1sj.base")   # "1sj" bukan identifier -> tidak bisa di-import biasa
_i = importlib.import_module("commands.1sj.bl_get_info")
SJ1Command, CmdId = _b.SJ1Command, _b.CmdId

HEADER_SIZE = 0x200
CHUNK       = 512
REGION_MAX  = 160 * 1024
FRAME_TRIES = 3          # kirim ulang frame yang di-NAK / tak terjawab (di luar retry xfer)


def parse_image(raw: bytes):
    """-> (full, body, version4, crc). full = header + body (body dipad 0xFF ke kelipatan 4)."""
    if len(raw) < HEADER_SIZE + 4 or int.from_bytes(raw[4:8], "big") != len(raw) - HEADER_SIZE:
        raise ValueError("bukan image berheader 0x200 (butuh L4MPUv*.bin, bukan body saja)")
    body = bytearray(raw[HEADER_SIZE:])
    body += b"\xff" * (-len(body) % 4)
    if len(body) > REGION_MAX - HEADER_SIZE:
        raise ValueError(f"body {len(body)} B melebihi batas {REGION_MAX - HEADER_SIZE} B")
    return raw[:HEADER_SIZE] + bytes(body), bytes(body), raw[0:4], binascii.crc32(body) & 0xFFFFFFFF


def set_rdy_payload(body: bytes, crc: int, version: bytes) -> bytes:
    return len(body).to_bytes(4, "little") + crc.to_bytes(4, "little") + version


def frame_payload(frame_id: int, chunk: bytes) -> bytes:
    return frame_id.to_bytes(2, "little") + len(chunk).to_bytes(2, "little") + chunk


class BLWriteFirmware(SJ1Command):
    RETRIES = 3

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._fw_path     = p.get("fw_path", "")
        self._progress_cb = p.get("progress_cb")

    def _info_error(self, full: bytes):
        pr = self.xfer(CmdId.BL_GET_INFO)
        if not pr.valid or pr.error == "ACK":
            return self.fail(pr, "BL_GET_INFO (bootloader lama? update bootloader dulu)")
        try:
            i = _i.parse_info(pr.payload)
        except ValueError as e:
            return f"NG:BL_GET_INFO: {e}"
        if i["base"] != _i.WRITE_BASE:
            return f"NG:write base bootloader 0x{i['base']:08X} != host 0x{_i.WRITE_BASE:08X}"
        signed = any(b != 0xFF for b in full[0x08:0x08 + 64])
        if signed and not i["security"] & 1:
            return "NG:image bertanda tangan tapi bootloader tidak bisa memverifikasi - update bootloader dulu"
        return None

    def execute(self) -> str:
        if not self._fw_path:
            return "NG:firmware belum dipilih (buka OTA Settings)"
        if not os.path.isfile(self._fw_path):
            return f"NG:file tidak ditemukan: {self._fw_path}"
        try:
            with open(self._fw_path, "rb") as f:
                full, body, version, crc = parse_image(f.read())
        except ValueError as e:
            return f"NG:{os.path.basename(self._fw_path)}: {e}"

        err = self._info_error(full)
        if err:
            return err

        pr = self.xfer(CmdId.BL_SET_RDY, set_rdy_payload(body, crc, version), timeout=15.0, retries=2)
        if not self.is_ack(pr):
            return self.fail(pr, "BL_SET_RDY (unit harus di bootloader)")

        frames = (len(full) + CHUNK - 1) // CHUNK
        for fid in range(frames):
            payload = frame_payload(fid, full[fid * CHUNK:(fid + 1) * CHUNK])
            for _ in range(FRAME_TRIES):
                pr = self.xfer(CmdId.BL_FW_DATA, payload, timeout=2.0)
                if self.is_ack(pr):
                    break
            else:
                return self.fail(pr, f"BL_FW_DATA frame {fid}/{frames - 1} gagal - ulangi OTA dari awal")
            if self._progress_cb:
                self._progress_cb((fid + 1) * 100.0 / frames)

        return (f"OK:Image: {os.path.basename(self._fw_path)}\nVersion: {'.'.join(str(b) for b in version)}\n"
                f"Body: {len(body)} B\nCRC32: 0x{crc:08X}\nFrames: {frames}")


if __name__ == "__main__":
    import tempfile
    body = bytes(range(250)) + b"\x01\x02"                         # 252 B -> sudah kelipatan 4
    hdr = bytearray(b"\xff" * HEADER_SIZE)
    hdr[0:4] = bytes([1, 37, 1, 0]); hdr[4:8] = (len(body)).to_bytes(4, "big")
    full, b, ver, crc = parse_image(bytes(hdr) + body)
    assert b == body and ver == bytes([1, 37, 1, 0]) and crc == binascii.crc32(body) & 0xFFFFFFFF
    assert len(set_rdy_payload(b, crc, ver)) == 12                 # firmware: 4+4+4, selain itu NAK
    odd = bytes(hdr[:4]) + (5).to_bytes(4, "big") + bytes(hdr[8:]) + b"\xaa\xbb\xcc\xdd\xee"
    assert parse_image(odd)[1] == b"\xaa\xbb\xcc\xdd\xee\xff\xff\xff"   # pad 0xFF sebelum CRC
    p = frame_payload(1, bytes(512))
    assert p[:4] == b"\x01\x00\x00\x02" and len(p) == 516          # id(2 LE) len(2 LE) data
    for bad in (body, bytes(hdr) + body[:-1]):
        try:
            parse_image(bad); raise SystemExit("harus gagal")
        except ValueError:
            pass
    # alur lengkap dengan xfer palsu: frame ke-1 di-NAK sekali lalu ACK -> harus diulang, bukan dilewati
    class _Fake(BLWriteFirmware):
        def __init__(s, path):
            super().__init__(params={"fw_path": path}); s.log = []; s.nak = True
        def xfer(s, cmd, data=b"", timeout=None, retries=None):
            R = _b.ParseResult
            s.log.append((cmd, data[:2]))
            if cmd == CmdId.BL_GET_INFO:
                return R(raw=b"", payload=bytes([1, 0, 0x80, 0, 8, 0, 0x80, 2, 0, 0, 2, 0]), valid=True)
            if cmd == CmdId.BL_FW_DATA and data[:2] == b"\x01\x00" and s.nak:
                s.nak = False
                return R(raw=b"", payload=b"", valid=False, error="NAK")
            return R(raw=b"", payload=b"", valid=True, error="ACK")
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as t:
        t.write(bytes(hdr) + body * 3)                              # header + 756 B -> 3 frame
        path = t.name
    big = bytes(hdr)[:4] + (len(body) * 3).to_bytes(4, "big") + bytes(hdr)[8:]
    open(path, "wb").write(big + body * 3)
    f = _Fake(path); out = f.execute(); os.unlink(path)
    assert out.startswith("OK:") and "Frames: 3" in out, out
    sent = [d for c, d in f.log if c == CmdId.BL_FW_DATA]
    assert sent == [b"\x00\x00", b"\x01\x00", b"\x01\x00", b"\x02\x00"], sent
    print("bl_write_firmware OK")
