"""
tools/check_ota_multi.py -- self-check FOTA multi-device (loaders/cl23._CL23FlashStep).
Tanpa hardware: adapter & command dipalsukan.  Jalankan: python tools/check_ota_multi.py
"""
import os, sys
_R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(_R, "lib"), _R]

import serial_manager as sm
import loaders.cl23 as L
from validation_rules import apply_expect_check
from controllers import keepalive as ka

CONNS   = ["ch340", "ch340@COM6", "ch340@COM7"]
replies = {}
called  = []
sm.connect_all_ports = lambda base: list(CONNS)
sm.get_comm = lambda c: None          # label port jatuh ke nama koneksi


class FakeCmd:
    def __init__(self, conn=None, params=None):
        self.conn, self.p = conn, params or {}

    def execute(self):
        called.append(self.conn)
        if self.p.get("progress_cb"):
            self.p["progress_cb"](100)
        return replies[self.conn]


def step(expect=None, multi=True, progress=None):
    s = L._CL23FlashStep(FakeCmd, "ch340", {}, label="Get User Config",
                         expect=expect, multi=multi)
    if progress is not None:
        s.set_progress_cb(progress.append)
    called.clear()
    return s.run()


EXP = {"Activation": "Deactivated"}

# 1. semua OK -> hasil gabungan, expect controller tetap lolos
L.reset_multi_ota()
replies.update(dict.fromkeys(CONNS, "OK:Activation: Deactivated"))
pg = []
r = step(EXP, progress=pg)
assert r.startswith("OK:3/3 device OK"), r
assert apply_expect_check(r, EXP) == r, r
assert sorted(called) == sorted(CONNS)
assert pg[0] == 0 and pg[-1] == 100, pg       # bar = device paling lambat

# 2. satu device gagal expect -> gugur, sisanya jalan terus
replies["ch340@COM6"] = "OK:Activation: Activated"
r = step(EXP)
assert r.startswith("OK:2/3 device OK") and "COM6 gugur" in r, r
assert apply_expect_check(r, EXP) == r, r

# 3. device yang gugur tidak ikut step berikutnya
replies["ch340@COM6"] = "OK"
r = step()
assert "ch340@COM6" not in called and len(called) == 2, called

# 4. semua NG -> NG, tidak digugurkan (retry controller ulang semua)
replies.update(dict.fromkeys(CONNS, "NG:Timeout"))
r = step()
assert r.startswith("NG:") and len(L._multi_dropped) == 1, (r, L._multi_dropped)

# 5. run baru -> semua ikut lagi
L.reset_multi_ota()
replies.update(dict.fromkeys(CONNS, "OK"))
step()
assert sorted(called) == sorted(CONNS)

# 6. multi_device=false / satu adapter -> alur lama, hasil mentah
assert step(multi=False) == "OK" and called == ["ch340"]
L.reset_multi_ota()
sm.connect_all_ports = lambda base: ["ch340"]
assert step() == "OK" and called == ["ch340"]

# 7. keepalive pause berhitung: ping baru jalan setelah semua resume
ka.pause_global(); ka.pause_global(); ka.resume_global()
assert ka._PAUSE_EVT.is_set()
ka.resume_global()
assert not ka._PAUSE_EVT.is_set()

print("check_ota_multi: semua OK")
