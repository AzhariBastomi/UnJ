"""
commands/1sj/base.py - Dasar semua command 1SJ LCU (SCP bootloader).

Jalur (docs 1sj-lcu Docs/DALI_COMMUNICATION.md §3.2):
  PC --115200--> DALI Bridge (USART3) --9600 inverted--> pair PB6/PB7 --> bootloader DALI_Test
Koneksi "uart" di config/config.json = port HOST bridge (bukan LCU langsung).
SCP hanya dilayani bootloader; app memakai pair yang sama untuk DALI asli.

Beda dengan CL23 (commands/cl23/base.py):
  - Frame >255 B (BL_FW_DATA 512 B) pakai LEN=0xFF TANPA EXT_LEN 2-byte; firmware
    menghitung panjang asli dari field len payload (scp.c, docs §5).
  - Kegagalan validasi frame dibalas SATU byte mentah 0xE0..0xE6 (docs §4), tidak
    ikut jadi frame sehingga parser CL23 membuangnya; dibaca dari byte mentah.
Framing/ACK-NAK/CRC (MPEG-2, LE) selebihnya sama, jadi _normalize_framed_status
dan parser "cl23" dipakai ulang.
"""

import logging
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))

import serial_manager as sm
from crccheck.crc import Crc32Mpeg2
from commands.cl23.base import CL23Command
from serial_comm import ParseResult

_log = logging.getLogger(__name__)


class CmdId:
    """tsm_scp_cmd_t bootloader (DALI_Test/Core/Lib/Inc/scp.h)."""
    PING                = 0
    USR_REBOOT_BL       = 5      # di bootloader hanya ACK (no-op)
    BL_SET_RDY          = 100
    BL_FW_DATA          = 101
    BL_GOTO_APP         = 102
    BL_GOTO_FTM_MODE    = 103    # no-op (USE_FTM_MODE 0)
    BL_SET_COMM         = 104
    BL_GET_COMM         = 105
    BL_GET_INFO         = 106


# Balasan 1 byte mentah dari scp_process_received_command() (docs §4)
SCP_ERR = {
    0xE0: "START_BYTE_ERR (tidak ada SOT 0x01)",
    0xE1: "SOT_ERR",
    0xE2: "LEN_ERR",
    0xE3: "EOT_ERR (frame terpotong/ada gap antar byte)",
    0xE4: "CRC_ERR",
    0xE5: "CMD_ERR (opcode tidak dikenal bootloader)",
    0xE6: "MODE_ERR (handle bukan mode SCP bootloader)",
}

NO_REPLY_HINT = ("tidak ada respons - cek DALI Bridge terhubung, kabel pair PB6/PB7, "
                 "dan unit harus sedang di bootloader (app tidak melayani SCP di pair ini)")


def build_frame(cmd_id: int, data: bytes = b"") -> bytes:
    """FF FF | 01 0F 00 | LEN | 02 | CMD | DATA | 03 | CRC32-MPEG2 LE | 04.

    LEN = 12 + len(data); di atas 0xFF ditulis literal 0xFF (escape BL_FW_DATA).
    """
    n = 12 + len(data)
    body = (b"\x01\x0f\x00" + bytes([n if n <= 0xFF else 0xFF]) + b"\x02"
            + bytes([cmd_id]) + data + b"\x03")
    return b"\xff\xff" + body + Crc32Mpeg2.calc(body).to_bytes(4, "little") + b"\x04"


def connect_error(conn: str) -> str:
    """Alasan koneksi gagal, dari percobaan buka port langsung (tampil di popup, tanpa buka Debug)."""
    import serial
    port  = sm._resolve_port(conn)
    ports = ", ".join(sm._available_ports()) or "tidak ada"
    if port is None:
        return f"port tidak ditemukan (port tersedia: {ports})"
    try:
        serial.Serial(port).close()
        return f"{port} bisa dibuka, coba Run lagi (port tersedia: {ports})"
    except Exception as e:
        return f"{port}: {e} (port tersedia: {ports})"


def diagnose(raw: bytes) -> str:
    """Terjemahkan byte mentah balasan yang tidak membentuk frame jadi pesan."""
    if not raw:
        return f"Timeout - {NO_REPLY_HINT}"
    for b in raw:
        if b in SCP_ERR:
            return f"Bootloader menolak frame: {SCP_ERR[b]}"
    return f"Timeout - respons tidak valid: {raw[:16].hex(' ')}"


class SJ1Command(CL23Command):
    """Base command 1SJ. Subclass cukup override execute()."""

    CONN    = "uart"
    TIMEOUT = 2.0

    def xfer(self, cmd_id: int, data: bytes = b"", timeout: float = None,
             retries: int = None) -> ParseResult:
        comm = sm.get_comm(self._conn)
        if comm is None or not comm.is_connected():
            sm.connect(self._conn)          # auto-connect app retry tiap 5 dtk; coba sekali sekarang
            comm = sm.get_comm(self._conn)
            if comm is None or not comm.is_connected():
                return ParseResult(raw=b"", payload=b"", valid=False,
                                   error=f"Koneksi '{self._conn}' tidak terhubung - {connect_error(self._conn)}")
        timeout  = timeout or self._timeout
        attempts = max(1, int(retries if retries is not None else self._retries))
        frame    = build_frame(cmd_id, data)
        raw      = bytearray()
        pr       = None

        with sm.get_lock(self._conn):
            for _ in range(attempts):
                comm._parser._buf.clear()
                try:
                    comm._port.reset_input_buffer()
                except Exception:
                    pass
                raw.clear()
                got, ev = [None], threading.Event()

                def _on_data(r, _g=got, _e=ev):
                    # frame balasan: 01 0f <cmd> ... ; abaikan sisa command lain
                    if r.valid and len(r.raw) >= 3 and r.raw[:2] == b"\x01\x0f" and r.raw[2] != cmd_id:
                        return
                    _g[0] = r
                    _e.set()

                comm.on_data(_on_data)
                if hasattr(comm, "on_raw"):
                    comm.on_raw(raw.extend)
                try:
                    getattr(comm._parser, "_log", _log).debug(
                        "[1SJ TX] cmd=%d len=%dB %s", cmd_id, len(frame),
                        frame[:32].hex(" ") + (" ..." if len(frame) > 32 else ""))
                    comm._port.write(frame)
                except Exception as e:
                    comm.off_data(_on_data)
                    return ParseResult(raw=b"", payload=b"", valid=False, error=str(e))
                ev.wait(timeout=timeout)
                comm.off_data(_on_data)
                if hasattr(comm, "off_raw"):
                    comm.off_raw(raw.extend)
                pr = got[0]
                if pr is not None:
                    break

        if pr is None:
            pr = ParseResult(raw=bytes(raw), payload=b"", valid=False, error=diagnose(bytes(raw)))
        return self._normalize_framed_status(pr)

    @staticmethod
    def fail(pr: ParseResult, what: str) -> str:
        """Pesan NG seragam dari hasil xfer yang gagal/ditolak."""
        return f"NG:{what}: {pr.error}"

    @staticmethod
    def is_ack(pr: ParseResult) -> bool:
        return pr.valid and pr.error == "ACK"


if __name__ == "__main__":
    # Self-check: frame kecil, frame BL_FW_DATA 512 B (len=0xFF), diagnosa.
    f = build_frame(CmdId.PING)
    assert f[:5] == b"\xff\xff\x01\x0f\x00" and f[5] == 12 and f[-1] == 4 and len(f) == 2 + 12
    assert f[2 + 6] == 0x03 and f[2 + 5] == CmdId.PING
    assert Crc32Mpeg2.calc(f[2:-5]).to_bytes(4, "little") == f[-5:-1]
    big = build_frame(CmdId.BL_FW_DATA, bytes(516))          # id(2)+len(2)+512
    assert big[5] == 0xFF and len(big) == 2 + 528            # firmware: payload + 16
    assert "CRC_ERR" in diagnose(b"\xe4") and "Timeout" in diagnose(b"")
    print("1sj base OK")
