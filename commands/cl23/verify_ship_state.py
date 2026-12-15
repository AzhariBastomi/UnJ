"""
commands/cl23/verify_ship_state.py -- baca-ulang ship state (pasangan GET untuk
set_ship_state / CMD 118).
Firmware tidak punya perintah "get ship state". CMD 118 menyimpan config ke
EEPROM: page 60 (user config) dan page 57 (radio LoRa: tx_power, dr, rx1 delay,
ADR, class). GET_LORA_DATA (cmd 0x16) TIDAK dipakai untuk membandingkan: ia
melaporkan nilai LIVE di MAC (DR/TX power/RX1/ADR), yang baru berubah setelah
boot atau join berikutnya. Temuan bench 2026-12-15: sesudah CMD 118 live masih
dr=0 rx1=5s adr=ON, padahal yang ditulis dr=1 rx1=1s adr=OFF.
Jadi dibandingkan: USR_GET_CONFIG (resolution, period, timezone, msg_type) dan
EEPROM page 57 (tx_power, dr, rx1_ms, adr, dev_class) dengan nilai yang ditulis
(commissioning.json -> blok set_ship_state, atau params). Nilai live ikut
dilaporkan sebagai info saja.
Layout page 57: [0] tx_pwr [1] dr [2:6] rx1_ms LE [6:10] last tx [10] ADR
(0xA0 off / 0xA1 on) [11] cflist [12] class.
"""
import json
import os as _os
try:
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.user_get_config import UserGetConfig
except ImportError:
    import sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId
    from commands.cl23.user_get_config import UserGetConfig

_COMMISSIONING = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "config", "commissioning.json")
_KEYS = ("resolution", "period", "timezone", "msg_type", "dr", "tx_power", "adr", "dev_class", "rx1_ms")
_ADR_OFF, _ADR_ON = 0xA0, 0xA1
_PAGE_RADIO = 57


def compare(user_d: bytes, radio_page: bytes, exp: dict) -> tuple:
    """Return (mismatch, info, checked). Murni, tanpa I/O."""
    if len(user_d) < 14:
        return [f"USR_GET_CONFIG terlalu pendek ({len(user_d)} B)"], [], []
    if len(radio_page) < 13:
        return [f"page {_PAGE_RADIO} terlalu pendek ({len(radio_page)} B)"], [], []
    _alarm, o = UserGetConfig._layout(user_d)
    tz = int.from_bytes(bytes([user_d[o + 1]]), "little", signed=True)
    adr_byte = radio_page[10]
    got = {"resolution": user_d[9], "period": user_d[o], "timezone": tz, "msg_type": user_d[o + 2],
           "tx_power": radio_page[0], "dr": radio_page[1],
           "rx1_ms": int.from_bytes(radio_page[2:6], "little"),
           "adr": 1 if adr_byte == _ADR_ON else 0 if adr_byte == _ADR_OFF else -1,
           "dev_class": radio_page[12]}
    bad, ok = [], []
    for k in _KEYS:
        want = int(exp[k])
        if got[k] == want:
            ok.append(k)
        else:
            shown = f"0x{adr_byte:02X}" if k == "adr" and got[k] == -1 else got[k]
            bad.append(f"{k}: unit={shown} tulis={want}")
    return bad, [], ok


def compare_live(d: bytes, exp: dict) -> tuple:
    """Nilai LIVE MAC dari GET_LORA_DATA (hanya valid setelah boot/join). Return (bad, skipped, ok)."""
    if len(d) < 58:
        return [f"GET_LORA_DATA terlalu pendek ({len(d)} B)"], [], []
    got = {"tx_power": d[54], "dr": d[55], "rx1_ms": d[56] * 1000, "adr": d[57]}
    bad, skip, ok = [], [], []
    for k, v in got.items():
        raw = d[{"tx_power": 54, "dr": 55, "rx1_ms": 56, "adr": 57}[k]]
        if raw == 0xFF:
            skip.append(k)          # MAC belum siap
        elif v == int(exp[k]):
            ok.append(k)
        else:
            bad.append(f"{k}: live={v} tulis={int(exp[k])}")
    return bad, skip, ok


class VerifyShipState(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        self._p = dict(params or {})

    def _expected(self) -> dict:
        exp = {}
        try:
            with open(_COMMISSIONING, encoding="utf-8") as f:
                exp = dict(json.load(f).get("set_ship_state", {}))
        except Exception:
            pass
        exp.update({k: v for k, v in self._p.items() if k in _KEYS})
        return exp

    def execute(self) -> str:
        exp = self._expected()
        miss = [k for k in _KEYS if exp.get(k) is None]
        if miss:
            return f"NG:nilai ship state tidak lengkap: {', '.join(miss)}"
        if self._p.get("live"):
            lv = self.xfer(CmdId.GET_LORA_DATA)
            if not lv.valid:
                return f"NG:GET_LORA_DATA {lv.error}"
            bad, skip, ok = compare_live(lv.payload, exp)
            note = f" (dilewati, MAC belum siap: {', '.join(skip)})" if skip else ""
            if bad:
                return "NG:nilai live MAC tidak mengikuti ship state setelah boot - " + "; ".join(bad) + note
            if not ok:
                return "NG:semua nilai live 0xFF - MAC belum siap, tidak ada yang bisa diverifikasi"
            return f"OK:live MAC sesuai ship state ({', '.join(ok)}){note}"
        u = self.xfer(CmdId.USR_GET_CONFIG)
        if not u.valid:
            return f"NG:USR_GET_CONFIG {u.error}"
        pg = self.xfer(CmdId.EEPROM_PAGE_READ, bytes([_PAGE_RADIO]))
        if not pg.valid:
            return f"NG:page {_PAGE_RADIO} tidak terbaca ({pg.error})"
        bad, _info, ok = compare(u.payload, pg.payload, exp)
        live = ""
        lv = self.xfer(CmdId.GET_LORA_DATA)
        if lv.valid and len(lv.payload) >= 58:
            d = lv.payload
            live = (f" | live MAC (info, berubah setelah boot/join): dr={d[55]} "
                    f"tx_power={d[54]} rx1={d[56]}s adr={'ON' if d[57] == 1 else 'OFF'}")
        if bad:
            return "NG:ship state di EEPROM tidak sesuai - " + "; ".join(bad) + live
        return f"OK:ship state tersimpan sesuai ({', '.join(ok)}){live}"


if __name__ == "__main__":
    exp = dict(resolution=1, period=2, timezone=7, msg_type=1, dr=1, tx_power=0, adr=0, dev_class=2, rx1_ms=1000)
    user = bytearray(16); user[9] = 1; user[12] = 2; user[13] = 7; user[14] = 1   # layout >=15 B: o=12
    page = bytearray(16); page[0] = 0; page[1] = 1; page[2:6] = (1000).to_bytes(4, "little")
    page[10] = _ADR_OFF; page[11] = 0x3F; page[12] = 2
    bad, _i, ok = compare(bytes(user), bytes(page), exp)
    assert not bad and len(ok) == 9, (bad, ok)
    # bench 2026-12-15: page 57 masih default (dr2, rx1 5000, ADR on, class A) -> harus ketahuan
    page2 = bytearray(page); page2[1] = 2; page2[2:6] = (5000).to_bytes(4, "little"); page2[10] = _ADR_ON; page2[12] = 0
    bad = compare(bytes(user), bytes(page2), exp)[0]
    assert len(bad) == 4 and bad[0].startswith("dr:"), bad
    page3 = bytearray(page); page3[10] = 0x00
    assert "adr: unit=0x00 tulis=0" in compare(bytes(user), bytes(page3), exp)[0][0]
    assert compare(b"\x00" * 5, bytes(page), exp)[0] and compare(bytes(user), b"\x00" * 4, exp)[0]
    live = bytearray(58); live[54] = 0; live[55] = 1; live[56] = 1; live[57] = 0
    assert compare_live(bytes(live), exp)[0] == [] and len(compare_live(bytes(live), exp)[2]) == 4
    live[55] = 0; live[56] = 5; live[57] = 1      # bench: nilai default, belum ikut ship state
    assert len(compare_live(bytes(live), exp)[0]) == 3
    live[54] = live[55] = live[56] = live[57] = 0xFF
    assert compare_live(bytes(live), exp)[2] == [] and len(compare_live(bytes(live), exp)[1]) == 4
    print("verify_ship_state self-check OK")
