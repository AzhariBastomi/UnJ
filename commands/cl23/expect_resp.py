"""
commands/cl23/expect_resp.py -- kirim satu perintah SCP dan nilai: unit HARUS menjawab ACK atau NAK.
Untuk uji penolakan (NAK = lulus), mis. kartu PROV-16: tulis provisioning saat sesi LoRaWAN aktif harus NAK
(firmware: calestek_lrwan_begin_config_update() menolak saat session_active), saat nonaktif harus ACK.
Params: cmd (nama CmdId, mis. "SET_DEV_CLASS"), payload (hex, mis. "00"), expect ("ack" | "nak").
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


def classify(valid: bool, error: str, payload: bytes) -> str:
    """'ack' | 'nak' | 'other:<detail>'. Murni, tanpa I/O."""
    if payload[:1] == b"\x0f" or (not valid and "NAK" in str(error).upper()):
        return "nak"
    if valid or error == "ACK":
        return "ack"
    return f"other:{error}"


class ExpectResp(CL23Command):
    RETRIES = 1   # tulis provisioning: jangan diulang

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._cmd = p.get("cmd", "SET_DEV_CLASS")
        self._payload = bytes.fromhex(str(p.get("payload", "00")))
        self._expect = str(p.get("expect", "ack")).lower()

    def execute(self) -> str:
        if self._expect not in ("ack", "nak") or not hasattr(CmdId, self._cmd):
            return f"NG:param tidak valid (cmd={self._cmd}, expect={self._expect})"
        r = self.xfer(getattr(CmdId, self._cmd), self._payload)
        got = classify(r.valid, r.error, bytes(r.payload or b""))
        if got == self._expect:
            return f"OK:{self._cmd} dijawab {got.upper()} sesuai harapan"
        return f"NG:{self._cmd} dijawab {got.upper()}, harusnya {self._expect.upper()}"


if __name__ == "__main__":
    assert classify(False, "NAK", b"\x0f") == "nak"
    assert classify(True, "", b"\x11") == "ack" and classify(False, "ACK", b"") == "ack"
    assert classify(False, "timeout", b"").startswith("other")
    print("expect_resp self-check OK")
