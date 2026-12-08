"""
commands/cl23/bl_idle_check.py — RST-03: bootloader idle harus bertahan tanpa reset

Kartu Trello RST-03: bootloader mereset watchdog sekali per loop lalu tidur tanpa timer
wake, jadi bootloader yang idle ter-reset sekitar tiap 32 detik. Lulus bila idle minimal
10 menit tanpa reset, dalam 3 percobaan.

Cara kerja: baca record sesi BL (cmd 108) -> diam idle_s detik TANPA traffic -> baca lagi.
Keepalive PING di-pause selama command ini: PING membangunkan BL dan mereset watchdog,
sehingga bug yang dicari tersembunyi. Reset BL terdeteksi dari kenaikan session_counter
(page 56 [14:17], naik tiap boot BL) dan live_session_counter ([18:21], BL >= v1.3.0).

Params: idle_s (detik, default 600).
Syarat: unit di Bootloader (byte [17] balasan 108 = 2). Read-only, tidak menulis apa pun.
"""

import logging
import time
_log = logging.getLogger(__name__)

try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId

IMAGE_BL       = 2
DEFAULT_IDLE_S = 600


def parse_session(d: bytes):
    """Field cmd 108 yang dipakai tes ini. None kalau payload terlalu pendek."""
    if len(d) < 18:
        return None
    return {
        "valid":   d[0],
        "counter": int.from_bytes(d[14:17], "little"),
        "image":   d[17],
        "live":    int.from_bytes(d[18:21], "little") if len(d) >= 21 else None,
    }


def judge(a: dict, b: dict, idle_s: float):
    """Bandingkan pembacaan sebelum (a) dan sesudah (b) idle. Return (ok, teks)."""
    if a["image"] != IMAGE_BL or b["image"] != IMAGE_BL:
        return False, ("responder bukan Bootloader (sebelum=%d, sesudah=%d). RST-03 hanya "
                       "untuk bootloader idle" % (a["image"], b["image"]))
    deltas = {}
    if a["valid"] and b["valid"]:
        deltas["session_counter"] = (a["counter"], b["counter"])
    if a["live"] is not None and b["live"] is not None:
        deltas["live_session_counter"] = (a["live"], b["live"])
    if not deltas:
        return False, "tidak ada counter yang bisa dibandingkan (record sesi valid=0 dan tanpa live counter)"
    lines = [f"{k}: {x} -> {y} (selisih {y - x})" for k, (x, y) in deltas.items()]
    changed = [y - x for x, y in deltas.values() if y != x]
    if not changed:
        return True, f"tidak ada reset selama idle {idle_s:g} detik\n" + "\n".join(lines)
    n = max(abs(c) for c in changed)
    return False, (f"bootloader ter-reset sendiri saat idle {idle_s:g} detik (~{n} kali, "
                   f"interval kira-kira {idle_s / n:.0f} detik)\n" + "\n".join(lines))


class BLIdleCheck(CL23Command):
    """Tes RST-03. Read-only; keepalive di-pause sepanjang command."""

    TIMEOUT = 3.0

    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._idle_s = max(1.0, float(p.get("idle_s", DEFAULT_IDLE_S)))

    def execute(self) -> str:
        try:
            from controllers.keepalive import pause_global, resume_global
        except ImportError:
            pause_global = resume_global = lambda: None
        pause_global()
        try:
            return self._run()
        finally:
            resume_global()

    def _read(self):
        r = self.xfer(CmdId.BL_GET_SESSION, timeout=self.TIMEOUT)
        if not r.valid or not r.payload:
            return None, f"NG:cmd 108 gagal: {r.error or 'tanpa payload'}"
        s = parse_session(r.payload)
        if s is None:
            return None, f"NG:payload cmd 108 terlalu pendek ({len(r.payload)} byte)"
        return s, None

    def _run(self) -> str:
        a, err = self._read()
        if err:
            return err
        if a["image"] != IMAGE_BL:
            return "NG:unit bukan di Bootloader (responder image=%d). RST-03 butuh bootloader idle" % a["image"]
        _log.info("  [bl_idle] awal: counter=%s live=%s, idle %gs tanpa traffic (PING di-pause)",
                  a["counter"], a["live"], self._idle_s)
        end = time.monotonic() + self._idle_s
        last_log = 0.0
        while True:
            left = end - time.monotonic()
            if left <= 0:
                break
            if time.monotonic() - last_log >= 60:
                _log.info("  [bl_idle] sisa %d detik", int(left))
                last_log = time.monotonic()
            time.sleep(min(1.0, left))
        b, err = self._read()
        if err:
            return err
        ok, text = judge(a, b, self._idle_s)
        return ("OK:" if ok else "NG:") + text


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    def _p(counter, live, image=2, valid=1):
        d = bytearray(21)
        d[0] = valid
        d[14:17] = counter.to_bytes(3, "little")
        d[17] = image
        d[18:21] = live.to_bytes(3, "little")
        return parse_session(bytes(d))
    assert judge(_p(5, 9), _p(5, 9), 600)[0]                       # tidak ada reset
    ok, t = judge(_p(5, 9), _p(23, 27), 600)
    assert not ok and "18 kali" in t                               # ~tiap 33 s
    assert not judge(_p(5, 9, image=1), _p(5, 9, image=1), 600)[0]  # unit di App
    assert judge(_p(5, 9, valid=0), _p(5, 9, valid=0), 600)[0]     # hanya live counter
    assert not judge(_p(5, 9, valid=0), _p(5, 10, valid=0), 600)[0]
    assert parse_session(bytes(10)) is None
    print("self-check OK")
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    print(BLIdleCheck(params={"idle_s": 30}).execute())
    sm.disconnect_all()
