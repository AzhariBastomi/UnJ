"""
commands/1sj/bl_get_info.py - BL_GET_INFO (CMD 106): ABI & region OTA bootloader.

Payload 12 B: [u8 abi][u32 write_base][u32 region_size][u16 header_size][u8 security]
security bit0 = tanda tangan Ed25519 dipaksa, bit1 = anti-rollback (LCU-063).
NG kalau abi != 1 atau write_base != 0x08008000 (pasangan host/bootloader tidak cocok).
"""

import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
_b = importlib.import_module("commands.1sj.base")   # "1sj" bukan identifier -> tidak bisa di-import biasa
SJ1Command, CmdId = _b.SJ1Command, _b.CmdId

EXPECT_ABI  = 1
WRITE_BASE  = 0x0800_8000


def parse_info(p: bytes) -> dict:
    if len(p) < 12:
        raise ValueError(f"payload {len(p)} B, butuh 12")
    return {"abi": p[0], "base": int.from_bytes(p[1:5], "little"),
            "region": int.from_bytes(p[5:9], "little"),
            "header": int.from_bytes(p[9:11], "little"), "security": p[11]}


class BLGetInfo(SJ1Command):

    def execute(self) -> str:
        pr = self.xfer(CmdId.BL_GET_INFO)
        if not pr.valid or pr.error == "ACK":
            return self.fail(pr, "BL_GET_INFO (bootloader lama tidak menjawab?)")
        try:
            i = parse_info(pr.payload)
        except ValueError as e:
            return f"NG:BL_GET_INFO: {e}"
        sec = i["security"]
        text = (f"ABI: {i['abi']}\nWrite base: 0x{i['base']:08X}\n"
                f"Region size: {i['region'] // 1024} KB\nHeader size: 0x{i['header']:X}\n"
                f"Signature: {'enforced' if sec & 1 else 'CRC only (dev)'}\n"
                f"Anti-rollback: {'on' if sec & 2 else 'off'}")
        if i["abi"] != EXPECT_ABI or i["base"] != WRITE_BASE:
            return (f"NG:ABI/write base tidak cocok (abi={i['abi']}, base=0x{i['base']:08X}; "
                    f"jig butuh abi={EXPECT_ABI}, base=0x{WRITE_BASE:08X})\n{text}")
        return "OK:" + text


if __name__ == "__main__":
    info = parse_info(bytes([1, 0, 0x80, 0, 8, 0, 0x80, 2, 0, 0, 2, 3]))
    assert info == {"abi": 1, "base": WRITE_BASE, "region": 0x28000, "header": 0x200, "security": 3}
    try:
        parse_info(b"\x01"); raise SystemExit("harus gagal")
    except ValueError:
        pass
    print("bl_get_info OK")
