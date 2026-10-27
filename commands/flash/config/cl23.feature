# File ini digenerate otomatis dari commands/flash/config/cl23.json
# Regenerasi setelah edit JSON: python tools/json_to_gherkin.py commands/flash/config/cl23.json
# Untuk ubah alur test cukup edit file ini -- tidak perlu sentuh JSON/Python.
# Urutan baris = urutan eksekusi. Hapus baris = step dilewati.
# prefix: flash:cl23

Feature: CL23

  Scenario: CL23
    Given Bootloader
    And Application
