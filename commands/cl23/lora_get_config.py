"""
commands/cl23/lora_get_config.py — Get LoRaWAN Config (CMD 0x16)
Response payload (58 bytes): full LoRaWAN configuration.
Byte ke-58 (index 57) = ADR, baru ada di firmware yang mendukung Set ADR
(CMD 0x25) — dibaca defensif, kalau payload cuma 57 byte ADR tidak ditampilkan.

Selain menampilkan config, step ini ikut memverifikasi dua hal yang jadi
fail-signature commissioning di firmware >= v1.5.1 (SOP sec.10):

  - NwkKey HARUS sama dengan AppKey. Kalau page 55 pernah ditulis sendiri
    (cmd 18) atau device masih image < v1.5.1, JoinAccept gagal MIC di
    LoRaWAN 1.0.3 dan device TIDAK PERNAH join. Perbaikan: jalankan ulang
    cmd 17 (LoraSetAppKey) yang me-mirror page 55, lalu reboot.
AppKey/NwkKey dari cmd 22 SELALU kembali nol (device tidak pernah membuka key,
SWM docs/device_flows_sop.md §2). Jadi keduanya ditampilkan "<redacted>" dan
cek NwkKey == AppKey hanya dijalankan kalau kedua slot berisi non-nol
(firmware lama) — membandingkan dua slot nol tidak membuktikan apa-apa.
TX power / DR / RX1 delay bernilai 0xFF = "MAC belum siap" (bukan 255).
JoinEUI SENGAJA tidak dicek di sini. Nilai benarnya beda per deployment
(commissioning.json punya profilnya sendiri, mis. 1111111111111111), dan
loader sudah membandingkannya lewat badge "vs Commissioning". Angka
0000000000000000 di SOP itu default kompilasi SWM, bukan aturan universal.

Cek hanya jalan saat join_mode = OTAA (ABP tidak memakai AppKey), dan bisa
dimatikan lewat params {"check_keys": false} kalau step dipakai sekadar untuk
dump config.

Referensi: SWM_Test_Scripts/docs/device_flows_sop.md sec.10
"""

import logging
_log   = logging.getLogger(__name__)
_ch340 = logging.getLogger("serial_comm.ch340")

try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId


MAC_NOT_READY = 0xFF
_ZERO16 = "00" * 16


def mac_field(v):
    """0xFF di TX power / DR / RX1 delay = sentinel firmware "MAC not ready"."""
    return "not ready (0xFF)" if v == MAC_NOT_READY else v


def key_text(hexstr: str) -> str:
    """Slot key nol = device menyembunyikan key → jangan tampil seperti key asli."""
    return "<redacted>" if hexstr in ("N/A", _ZERO16) else hexstr


class LoraGetConfig(CL23Command):

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._check_keys = bool(p.get("check_keys", True))

    def execute(self) -> str:
        result = self.xfer(CmdId.GET_LORA_DATA)
        if not result.valid:
            return f"NG:{result.error}"

        d = result.payload
        if len(d) < 10:
            return f"NG:payload terlalu pendek ({len(d)} bytes)"

        # Layout (58 bytes): class(1)+mode(1)+devaddr(4)+deveui(8)+joineui(8)+appkey(16)+nwkkey(16)+txpower(1)+dr(1)+rx1delay(1)+adr(1)
        class_map    = {0: "A", 1: "B", 2: "C"}
        mode_map     = {0: "NONE", 1: "ABP", 2: "OTAA"}

        config = {
            "lora_class":    class_map.get(d[0], f"unknown({d[0]})"),
            "join_mode":     mode_map.get(d[1], f"unknown({d[1]})"),
            "dev_addr":      f"0x{int.from_bytes(d[2:6], 'little').to_bytes(4,'big').hex()}",
            "dev_eui":       d[6:14].hex(),
            "join_eui":      d[14:22].hex(),
            "app_key":       d[22:38].hex() if len(d) >= 38 else "N/A",
            "nwk_key":       d[38:54].hex() if len(d) >= 54 else "N/A",
            "tx_power":      mac_field(d[54]) if len(d) > 54 else "N/A",
            "data_rate":     mac_field(d[55]) if len(d) > 55 else "N/A",
            "rx1_delay":     mac_field(d[56]) if len(d) > 56 else "N/A",
            # SWM LoraGetConfig.py juga baca byte ini secara opsional
            "adr":           ("ON" if d[57] == 1 else "OFF" if d[57] == 0
                              else f"unknown({d[57]})") if len(d) > 57 else "N/A",
        }

        self._config = config
        for k, v in config.items():
            _log.debug(f"  {k}: {v}")

        # ── Verifikasi commissioning (SOP sec.10, fw >= v1.5.1) ─────────────
        problems = []
        if self._check_keys and config["join_mode"] == "OTAA":
            if (config["app_key"] not in ("N/A", _ZERO16)
                    and config["nwk_key"] not in ("N/A", _ZERO16)
                    and config["nwk_key"] != config["app_key"]):
                problems.append(
                    "NwkKey != AppKey — JoinAccept gagal MIC di LoRaWAN 1.0.3, "
                    "device tidak akan join. Jalankan ulang Set AppKey (cmd 17) "
                    "yang me-mirror page 55, lalu reboot."
                )
        for p in problems:
            _log.warning("  [lora_cfg] %s", p)

        summary = (f"Class {config['lora_class']} | {config['join_mode']} | DR{config['data_rate']}"
                   f" | TxPwr {config['tx_power']} | ADR {config['adr']}")
        detail = "\n".join([
            f"Class      : {config['lora_class']}",
            f"Join Mode  : {config['join_mode']}",
            f"DevAddr    : {config['dev_addr']}",
            f"DevEUI     : {config['dev_eui']}",
            f"JoinEUI    : {config['join_eui']}",
            f"AppKey     : {key_text(config['app_key'])}",
            f"NwkKey     : {key_text(config['nwk_key'])}",
            f"TX Power   : {config['tx_power']}",
            f"Data Rate  : {config['data_rate']}",
            f"RX1 Delay  : {config['rx1_delay']}",
            f"ADR        : {config['adr']}",
        ] + (["", "Commissioning check"] + [f"  - {p}" for p in problems]
             if problems else []))

        if problems:
            return f"NG:{len(problems)} masalah commissioning — {problems[0].split(' — ')[0]}\n{detail}"
        return f"OK:{summary}\n{detail}"

    def get_config(self) -> dict:
        return getattr(self, "_config", {})

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    assert mac_field(0xFF) == "not ready (0xFF)" and mac_field(5) == 5
    assert key_text(_ZERO16) == "<redacted>" and key_text("ab" * 16) == "ab" * 16
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = LoraGetConfig().execute()
    print(result)
    sm.disconnect_all()
