"""
commands/1sj/ping.py - Ping bootloader 1SJ (CMD 0) = cek jalur DALI pair.

ACK berarti seluruh rantai hidup: PC -> DALI Bridge -> pair PB6/PB7 -> bootloader.
Kegagalan didiagnosa dari byte mentah (E0..E6 / senyap), lihat base.diagnose().
"""

import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
_b = importlib.import_module("commands.1sj.base")   # "1sj" bukan identifier -> tidak bisa di-import biasa
SJ1Command, CmdId = _b.SJ1Command, _b.CmdId


class Ping(SJ1Command):

    def execute(self) -> str:
        pr = self.xfer(CmdId.PING)
        return "OK" if self.is_ack(pr) else self.fail(pr, "Ping bootloader")


if __name__ == "__main__":
    import serial_manager as sm
    sm.connect("uart")
    print(Ping().execute())
