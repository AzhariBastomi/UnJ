"""
project.py — Project classification helpers.

"Project" = kumpulan test yang saling eksklusif (cl23 / flash / ota).
"Universal" = test yang bisa ditambahkan ke project mana saja.

Prefix cl23_*: (selain cl23: dan cl23_ota:) di-detect otomatis —
tidak perlu di-hardcode di sini ketika JSON baru ditambahkan.
"""

_PROJECT_PREFIXES: dict[str, list[str]] = {
    "cl23":  ["cl23:"],
    "flash": ["flash:"],
    "bexa":  ["bexa:"],
}
_PROJECT_SINGLES: dict[str, list[str]] = {}


def module_project(module_name: str) -> "str | None":
    """Return project name jika modul project-specific, else None (universal).

    Prefix cl23_*: yang tidak ada di _PROJECT_PREFIXES di-detect otomatis
    sebagai project dengan nama = prefix stem-nya (mis. 'cl23_join').
    """
    for proj, prefixes in _PROJECT_PREFIXES.items():
        if any(module_name.startswith(p) for p in prefixes):
            return proj
    for proj, singles in _PROJECT_SINGLES.items():
        if module_name in singles:
            return proj
    # Auto-detect: setiap "cl23_<stem>:<name>" → project "cl23_<stem>"
    if ":" in module_name:
        prefix = module_name.split(":")[0]
        if prefix.startswith(("cl23_", "1sj_")):
            return prefix
    return None


def detect_project(test_names: list) -> "str | None":
    """Deteksi project aktif dari daftar modul yang ada."""
    for name in test_names:
        proj = module_project(name)
        if proj:
            return proj
    return None
