"""
commands/1sj/bl_goto_app.py - BL_GOTO_APP (CMD 102), boot_reason NORMAL (0).

Bootloader memverifikasi image (CRC header / tanda tangan / anti-rollback), membalas ACK,
tunggu 500 ms lalu lompat ke 0x08008200. NAK = image ditolak, unit TETAP di bootloader.
Tidak boleh terkirim dua kali -> RETRIES = 1. Setelah ACK, app memakai pair untuk DALI asli,
jadi tidak ada ping SCP lanjutan.
"""

import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
_b = importlib.import_module("commands.1sj.base")   # "1sj" bukan identifier -> tidak bisa di-import biasa
SJ1Command, CmdId = _b.SJ1Command, _b.CmdId


class BLGotoApp(SJ1Command):
    RETRIES = 1

    def execute(self) -> str:
        pr = self.xfer(CmdId.BL_GOTO_APP, b"\x00")
        if self.is_ack(pr):
            return "OK"
        return self.fail(pr, "BL_GOTO_APP ditolak - verifikasi image gagal, unit tetap di bootloader")


if __name__ == "__main__":
    import serial_manager as sm
    sm.connect("uart")
    print(BLGotoApp().execute())
