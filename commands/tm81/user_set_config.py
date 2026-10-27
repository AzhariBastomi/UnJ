"""commands/tm81/user_set_config.py — Set User Config (CMD 0x07)

Kirim (12 byte):
  activation(1B) + initial_counter(4B) + counter_res(1B) +
  alarm(2B, u16 LE) + submit_id(1B) + timezone(1B) + msg_type(1B) +
  rollover_register(1B)

rollover_register (4..8) ditambahkan firmware terbaru; frame 11B lama
di-NAK. Nilai di luar 4..8 ditolak lokal sebelum dikirim.
Referensi: SWM_Test_Scripts/Src/UserSetConfig.py

counter_res: 0=1L, 1=10L, 2=100L, 3=0.1L
msg_type   : 0=Unconfirmed, 1=Confirmed, 2=Half confirmed
Defaults: activated, 0, RES_10L, 0, FIFTEEN_MINS, UTC+7, CONFIRMED, rollover 4
"""

import logging
_log = logging.getLogger(__name__)
try:
    from commands.tm81.base import TM81Command, CmdId
    from commands.tm81.dev_get_info import DevGetInfo
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.tm81.base import TM81Command, CmdId
    from commands.tm81.dev_get_info import DevGetInfo


class UserSetConfig(TM81Command):
    def __init__(self, conn=None, timeout=None, params=None):
        super().__init__(conn, timeout)
        p = params or {}
        self._activation    = 1   # selalu ACTIVATED — tujuan set_config adalah aktivasi
        self._counter       = p.get("initial_counter", 0)
        self._counter_res   = p.get("counter_res",   1)   # 1=RES_10L
        self._alarm         = p.get("alarm",         0)
        self._submit_id     = p.get("submit_id",     0)   # 0=FIFTEEN_MINS
        self._timezone      = p.get("timezone",      7)   # UTC+7
        self._msg_type      = p.get("msg_type",      1)   # 1=CONFIRMED
        self._rollover      = int(p.get("rollover_register", 4))

    @staticmethod
    def build_payload(activation=1, counter=0, counter_res=1, alarm=0,
                      submit_id=0, timezone=7, msg_type=1, rollover=4) -> bytes:
        """Payload USR_SET_CFG 12 byte — dipakai juga oleh reliability_f07."""
        return (
            int(activation).to_bytes(1, "little")
            + int(counter).to_bytes(4, "little")
            + int(counter_res).to_bytes(1, "little")
            + int(alarm).to_bytes(2, "little")
            + int(submit_id).to_bytes(1, "little")
            + int(timezone).to_bytes(1, "little", signed=True)   # signed: support UTC negatif
            + int(msg_type).to_bytes(1, "little")
            + int(rollover).to_bytes(1, "little")
        )

    def execute(self) -> str:
        if not 4 <= self._rollover <= 8:
            return f"NG:rollover_register harus 4..8, sekarang {self._rollover}"
        data = self.build_payload(self._activation, self._counter, self._counter_res,
                                  self._alarm, self._submit_id, self._timezone,
                                  self._msg_type, self._rollover)
        # Flow: Set Config OK → Get Device Info. Kalau ever_joined=True tapi
        # in_join_session=False, kirim ulang Set Config (cukup sekali saja).
        resent = False
        for attempt in range(2):
            result = self.xfer(CmdId.USR_SET_CFG, data)
            if not result.valid and result.error not in ("ACK",):
                return f"NG:{result.error}"
            if attempt:
                break
            gi = DevGetInfo(conn=self._conn, timeout=self._timeout)
            if gi.execute().startswith("OK"):
                info = gi.get_info()
                if info.get("ever_joined") and not info.get("in_join_session"):
                    _log.debug("  Ever joined & tidak in join session → kirim ulang Set Config")
                    resent = True
                    continue
            break
        SUBMIT = {0:"15min",1:"30min",2:"1h",3:"3h",4:"12h",5:"1day",6:"3day",7:"7day"}
        CRES   = {0:"1L",1:"10L",2:"100L",3:"0.1L"}
        ACT    = {0:"Deactivated",1:"Activated"}
        MSG    = {0:"Unconfirmed",1:"Confirmed",2:"Half confirmed"}
        tz_sign = "+" if self._timezone >= 0 else ""

        act    = ACT.get(self._activation, self._activation)
        res    = CRES.get(self._counter_res, self._counter_res)
        submit = SUBMIT.get(self._submit_id, self._submit_id)
        msg    = MSG.get(self._msg_type, self._msg_type)

        # Baris pertama = ringkasan singkat (tampil di row UI)
        brief = f"Activation: {act}  |  TZ: UTC{tz_sign}{self._timezone}"

        # Detail: satu field per baris (tampil saat di-klik)
        detail = "\n".join([
            f"Activation   : {act}",
            f"Init counter : {self._counter}",
            f"Counter res  : {res}",
            f"Alarm        : {self._alarm:#06x}",
            f"Submit rate  : {submit}",
            f"Timezone     : UTC{tz_sign}{self._timezone}",
            f"Msg type     : {msg}",
            f"Rollover reg : {self._rollover}",
        ] + (["Re-sent      : Yes (ever joined, not in join session)"] if resent else []))
        _log.debug(f"  User Set Config → OK  {brief}")
        return f"OK:{brief}\n{detail}"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    _p = UserSetConfig.build_payload(1, 12190, 1, 0, 2, 7, 1, 4)
    assert len(_p) == 12 and _p[-1] == 4 and _p[-3] == 7
    assert UserSetConfig(params={"rollover_register": 9}).execute().startswith("NG:rollover")

    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    # activation=1, initial_counter=0, alarm=0, timezone=7
    params = {}
    result = UserSetConfig(params=params).execute()
    print(result)
    sm.disconnect_all()
