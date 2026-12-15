"""Daftar semua tombol dinamis header.

Untuk project baru: tambah blok register() di bawah.
Tidak perlu sentuh file lain.
"""

import os
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

from app._btn_registry import register

# ------------------------------------------------------------------
# CL23 — Commissioning
# ------------------------------------------------------------------
register(
    prefixes      = ["cl23:", "cl23_"],
    excludes      = ["cl23_ota:", "cl23_ota2:", "cl23_ota_bl:", "cl23_kg200z_fr01_ota:"],
    label         = "⚙ Commissioning",
    dialog        = "ui.dialogs.JsonFieldSettingsDialog",
    on_save_attr  = "_on_any_dialog_saved",
    static_kwargs = {"json_path": os.path.join(_ROOT, "commands", "cl23", "config", "commissioning.json")},
)

# ------------------------------------------------------------------
# CL23 — OTA Settings
# ------------------------------------------------------------------
register(
    prefixes      = ["cl23_ota:", "cl23_ota2:", "cl23_ota_bl:", "cl23_kg200z_fr01_ota:"],
    label         = "⚙ OTA Settings",
    dialog        = "ui.dialogs.JsonFieldSettingsDialog",
    on_save_attr  = "_on_any_dialog_saved",
    kwargs_method = "_get_ota_dialog_kwargs",
)

# ------------------------------------------------------------------
# 1SJ — OTA Settings (suite 1sj_ota; suite 1sj_* lain tanpa tombol)
# ------------------------------------------------------------------
register(
    prefixes      = ["1sj_ota:"],
    label         = "⚙ 1SJ OTA Settings",
    dialog        = "ui.dialogs.JsonFieldSettingsDialog",
    on_save_attr  = "_on_any_dialog_saved",
    static_kwargs = {"json_path": os.path.join(_ROOT, "commands", "1sj", "config", "1sj_ota.json")},
)

# ------------------------------------------------------------------
# Flash
# ------------------------------------------------------------------
register(
    prefixes      = ["flash:"],
    label         = "⚙ Flash Settings",
    dialog        = "ui.dialogs.JsonFieldSettingsDialog",
    on_save_attr  = "_on_any_dialog_saved",
    kwargs_method = "_get_flash_dialog_kwargs",
)

# ------------------------------------------------------------------
# BEXA
# ------------------------------------------------------------------
register(
    prefixes      = ["bexa:"],
    label         = "⚙ BEXA Settings",
    dialog        = "ui.dialogs.JsonFieldSettingsDialog",
    on_save_attr  = "_on_any_dialog_saved",
    static_kwargs = {"json_path": os.path.join(_ROOT, "config", "bexa.json")},
)
