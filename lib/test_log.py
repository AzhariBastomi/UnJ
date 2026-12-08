"""
lib/test_log.py — Log hasil tiap step test: test point, test, dan balasannya.

Satu entri per eksekusi step (termasuk tiap retry):
  2026-12-08 16:30:12 | CL23_BL_IDLE_CHECK | BL Idle Check (CL23_BL_IDLE_CHECK_BL_IDLE_CHECK_1) | NG 600123ms
      <balasan step, baris lanjutan diberi indent>

Ditulis ke console (logger "testlog") dan ke file logs/test_YYYY-MM-DD.log di root repo
(*.log sudah di-ignore git). Gagal menulis log TIDAK boleh menggagalkan test.
"""

import datetime
import logging
import os

_log  = logging.getLogger("testlog")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_DIR  = os.path.join(_ROOT, "logs")


def format_entry(point: str, title: str, command: str, ok: bool, ms: int, reply: str,
                 now: "datetime.datetime | None" = None) -> str:
    ts = (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    head = f"{ts} | {point or '-'} | {title} ({command}) | {'OK' if ok else 'NG'} {ms}ms"
    body = "".join("\n    " + ln for ln in str(reply).strip().splitlines())
    return head + body


def log_step(point: str, title: str, command: str, ok: bool, ms: int, reply: str) -> None:
    try:
        entry = format_entry(point, title, command, ok, ms, reply)
        _log.info("[TESTLOG] %s", entry.replace("\n", "\n    "))
        os.makedirs(_DIR, exist_ok=True)
        path = os.path.join(_DIR, datetime.date.today().strftime("test_%Y-%m-%d.log"))
        with open(path, "a", encoding="utf-8") as f:
            f.write(entry + "\n")
    except Exception as e:
        _log.warning("Gagal menulis test log: %s", e)


if __name__ == "__main__":
    t = datetime.datetime(2026, 12, 8, 16, 30, 12)
    e = format_entry("CL23_BL_IDLE_CHECK", "BL Idle Check", "CMD", False, 600123, "NG:reset\nsession_counter: 5 -> 23", t)
    assert e.startswith("2026-12-08 16:30:12 | CL23_BL_IDLE_CHECK | BL Idle Check (CMD) | NG 600123ms\n    NG:reset\n    session")
    assert "| - |" in format_entry("", "x", "c", True, 1, "OK", t)
    print("self-check OK")
