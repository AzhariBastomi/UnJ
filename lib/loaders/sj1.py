"""
loaders/sj1.py - Test source 1SJ LCU (SCP bootloader lewat DALI Bridge).

Auto-discover semua <nama>.feature di commands/1sj/config/ (tanpa JSON suite; isi step dari
_steps.json). Suite OTA = .feature + JSON kecil bernama sama berisi "fw_version" + "_dialog"
(tombol "1SJ OTA Settings"), pola yang sama dengan suite lean CL23 (loaders/gherkin_lean.py).

Prefix = nama file, mis. 1sj_check:ping, 1sj_ota:write_fw. Koneksi serial: "sj1" (config.json).
"""

import logging
import os

from test_base    import TestBase
from test_modules import build_test_item
from loaders.base import JsonTestSource, _ROOT
from loaders.gherkin_lean import scan_lean_sources

_log = logging.getLogger(__name__)

_SJ1_CONFIG_DIR = os.path.join(_ROOT, "commands", "1sj", "config")
_SJ1_STEPS_JSON = os.path.join(_SJ1_CONFIG_DIR, "_steps.json")


class _ProgressStep(TestBase):
    """Bound run() agar TestController bisa memasang progress bar (step write_fw)."""

    def __init__(self, cmd_cls, params_fn):
        super().__init__()
        self._cmd_cls, self._params_fn = cmd_cls, params_fn

    def run(self) -> str:
        p = self._params_fn()
        if self._progress_cb:
            p["progress_cb"] = self.report_progress
        return self._cmd_cls(params=p).execute()


class SJ1TestSource(JsonTestSource):
    entity_label = "1SJ test"
    steps_json   = _SJ1_STEPS_JSON

    def _fw_path(self) -> str:
        fw = (self.read_json().get("fw_version") or "").strip()
        return fw if not fw or os.path.isabs(fw) else os.path.join(_ROOT, fw)

    def make_item(self, entry: dict):
        name, label = entry.get("name", "unknown"), entry.get("label", entry.get("name", "unknown"))
        desc, ttype = entry.get("description", ""), entry.get("type", "auto").lower()
        cmd_cls, err = self.resolve_command_class(entry.get("command_class", ""))
        static = dict(entry.get("params", {}))
        tag    = f"{self.prefix.upper()}_{name.upper()}"

        def _params() -> dict:
            p = dict(static)
            if name == "write_fw":
                p["fw_path"] = self._fw_path()
            return p

        if name == "write_fw":
            fw = self._fw_path()
            desc += (f"\nFile: {os.path.basename(fw)} ({os.path.getsize(fw) / 1024:.1f} KB)"
                     if os.path.isfile(fw) else "\n⚠ Belum ada firmware - buka 1SJ OTA Settings")

        if cmd_cls is None:
            run_fn = lambda: f"NG:{err or 'command_class tidak diset'}"
        elif ttype == "progress":
            run_fn = _ProgressStep(cmd_cls, _params).run
        else:
            def run_fn():
                try:
                    _log.info("[1SJ] %s", label)
                    return cmd_cls(params=_params()).execute()
                except Exception as e:
                    _log.exception("[1SJ] %s exception:", label)
                    return f"NG:{e}"

        kw = dict(title=label, command=tag, description=desc, run_fn=run_fn,
                  no_retry=entry.get("no_retry", False))
        if ttype == "progress":
            kw.update(steps=entry.get("steps", 50), step_ms=entry.get("step_ms", 200))
        item = build_test_item(ttype, **kw)
        item.expect = entry.get("expect") or {}
        return item


def _scan() -> list:
    # ota_only=False: suite tanpa JSON; ota_only=True: suite dengan JSON kecil fw_version.
    return (scan_lean_sources(_SJ1_CONFIG_DIR, SJ1TestSource, _SJ1_STEPS_JSON)
            + scan_lean_sources(_SJ1_CONFIG_DIR, SJ1TestSource, _SJ1_STEPS_JSON, ota_only=True))


_sj1_sources = _scan()


def get_sj1_sources() -> list:
    return list(_sj1_sources)


def load_sj1_test(module_name: str):
    """'1sj_check:ping' -> TestItem. KeyError kalau prefix bukan milik 1SJ."""
    for src in _sj1_sources:
        if module_name.startswith(f"{src.prefix}:"):
            return src.load_one(module_name[len(src.prefix) + 1:])
    raise KeyError(f"Suite 1SJ untuk '{module_name}' tidak ditemukan di {_SJ1_CONFIG_DIR}")
