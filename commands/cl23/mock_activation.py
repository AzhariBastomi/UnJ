"""commands/cl23/mock_activation.py — Mock Activation test

Langkah:
  1. RtcSetTime (sync ke PC)
  2. UserSetConfig (set config default)
  3. Poll DevGetInfo sampai ever_joined=1 AND last_uplink_success=1

Max retries: 12 × 10 detik = 120 detik
"""
try:
    from commands.cl23.base import CL23Command, CmdId
except ImportError:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
    from commands.cl23.base import CL23Command, CmdId

import time
from commands.cl23.rtc_set_time import RtcSetTime
from commands.cl23.user_set_config import UserSetConfig
from commands.cl23.dev_get_info import DevGetInfo
import logging
_log = logging.getLogger(__name__)


class MockActivation(CL23Command):
    MAX_RETRIES       = 12
    POLL_INTERVAL_SEC = 10

    def execute(self) -> str:
        # Step 1: sync RTC
        r = RtcSetTime(conn=self._conn).execute()
        if not r.startswith("OK"):
            return f"NG:RtcSetTime {r}"

        # Step 2: set user config
        r = UserSetConfig(conn=self._conn).execute()
        if not r.startswith("OK"):
            return f"NG:UserSetConfig {r}"

        # Step 3: poll DevGetInfo
        get_info = DevGetInfo(conn=self._conn)
        for attempt in range(1, self.MAX_RETRIES + 1):
            r = get_info.execute()
            if not r.startswith("OK"):
                return f"NG:DevGetInfo {r}"

            # Pakai flag hasil parse DevGetInfo (sesuai layout payload). Dulu index
            # 18/19 dibaca langsung = "last uplink OK" dan "uplink dalam retry",
            # bukan ever-joined (byte 17) + last-uplink-OK (byte 18) seperti SWM
            # MockActivation.py — sukses salah dinilai.
            info = get_info.get_info()
            if "ever_joined" not in info or "last_uplink_success" not in info:
                return "NG:payload terlalu pendek"

            join_st   = int(info["ever_joined"])
            uplink_st = int(info["last_uplink_success"])
            _log.debug(f"  [{attempt}/{self.MAX_RETRIES}] Join={join_st} Uplink={uplink_st}")

            if join_st == 1 and uplink_st == 1:
                _log.debug("  Activation sukses!")
                return "OK"

            if attempt < self.MAX_RETRIES:
                time.sleep(self.POLL_INTERVAL_SEC)

        return "NG:Activation timeout (120s)"

# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "..", "lib"))
    import serial_manager as sm
    sm.connect("ch340")
    result = MockActivation().execute()
    print(result)
    sm.disconnect_all()
