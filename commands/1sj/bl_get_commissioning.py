"""
commands/1sj/bl_get_commissioning.py - BL_GET_COMMISSIONING_SETTINGS (CMD 105), baca saja.

Record 92 B: SN(16) DevEUI(8) JoinEUI(8) AppKey(16) McAppSKey(16) McNwkSKey(16)
mc_addr(4 LE) group(1) rx1_delay(2 LE) freq(1) DR(1) tx_pow(1) alarm_mask(2 LE).
Key TIDAK ditampilkan (log jig tidak boleh memuat secret): hanya status terisi/kosong.
"""

import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
_b = importlib.import_module("commands.1sj.base")   # "1sj" bukan identifier -> tidak bisa di-import biasa
SJ1Command, CmdId = _b.SJ1Command, _b.CmdId


def parse_commissioning(d: bytes) -> str:
    if len(d) != 92:
        raise ValueError(f"record {len(d)} B, butuh 92")
    key = lambda b: "kosong (0x00)" if not any(b) else "terisi"
    sn = d[0:16].rstrip(b"\x00\xff").decode("ascii", "replace")
    return "\n".join([
        f"Serial Number: {sn}",
        f"DevEUI: {d[16:24].hex().upper()}",
        f"JoinEUI: {d[24:32].hex().upper()}",
        f"AppKey: {key(d[32:48])}",
        f"McAppSKey: {key(d[48:64])}",
        f"McNwkSKey: {key(d[64:80])}",
        f"McAddr: {int.from_bytes(d[80:84], 'little'):08X}",
        f"McGroup: {d[84]}",
        f"Rx1 Delay (ms): {int.from_bytes(d[85:87], 'little')}",
        f"Frequency: {921.2 + 0.2 * d[87]:.1f} MHz (id {d[87]})",
        f"Data Rate: DR{d[88]}",
        f"Tx Power: {d[89]}",
        f"Alarm Mask: {int.from_bytes(d[90:92], 'little'):04X}",
    ])


class BLGetCommissioning(SJ1Command):

    def execute(self) -> str:
        pr = self.xfer(CmdId.BL_GET_COMM)
        if not pr.valid or pr.error == "ACK":
            return self.fail(pr, "BL_GET_COMMISSIONING")
        try:
            return "OK:" + parse_commissioning(pr.payload)
        except ValueError as e:
            return f"NG:BL_GET_COMMISSIONING: {e}"


if __name__ == "__main__":
    rec = (b"SN001".ljust(16, b"\x00") + bytes(range(1, 9)) + bytes(8) + bytes([7] * 16)
           + bytes(32) + (0x26011101).to_bytes(4, "little") + b"\x00" + bytes(2) + b"\x07\x02\x00\xff\xff")
    out = parse_commissioning(rec)
    assert "DevEUI: 0102030405060708" in out and "AppKey: terisi" in out and "McAppSKey: kosong" in out
    assert "922.6 MHz" in out and "DR2" in out and "McAddr: 26011101" in out
    assert "07070707" not in out                       # key tidak bocor
    print("bl_get_commissioning OK")
