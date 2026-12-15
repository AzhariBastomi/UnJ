"""
commands/cl23/get_chip_id.py -- Get Chip ID (CMD 0x1E, TEST_GET_CHIP_ID)
Payload 2 byte: [0] alamat EEPROM I2C, [1] NOR flash id.
Build App: EEPROM 0xA0, NOR id 0x00 (tidak ada NOR) -> "a000".
Sebelum fix kartu #240 cmd ini selalu timeout di host script (panjang respons
tidak terdaftar); jig membaca frame apa adanya jadi tidak terpengaruh.
Param opsional: expect_eeprom_addr (default 0xA0).
"""
try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId


def parse_chip_id(payload: bytes, expect_eeprom_addr: int = 0xA0) -> str:
    if len(payload) < 2:
        return f"NG:payload terlalu pendek ({len(payload)} byte, harusnya 2)"
    addr, nor = payload[0], payload[1]
    text = f"eeprom_addr=0x{addr:02X} nor_id=0x{nor:02X} ({payload[:2].hex()})"
    if addr != expect_eeprom_addr:
        return f"NG:alamat EEPROM tidak sesuai (harus 0x{expect_eeprom_addr:02X}) {text}"
    return f"OK:chip id {text}"


class GetChipId(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._expect = int(p.get("expect_eeprom_addr", 0xA0))

    def execute(self) -> str:
        result = self.xfer(CmdId.TEST_GET_CHIP_ID)
        if not result.valid:
            if result.error == "NAK":
                return "NG:NAK -- cmd 30 ditolak (bukan build App?)"
            return f"NG:{result.error}"
        return parse_chip_id(result.payload, self._expect)


if __name__ == "__main__":
    assert parse_chip_id(bytes([0xA0, 0x00])).startswith("OK:")
    assert parse_chip_id(bytes([0xA2, 0x00])).startswith("NG:")
    assert parse_chip_id(b"\xa0").startswith("NG:")
    print("get_chip_id self-check OK")
