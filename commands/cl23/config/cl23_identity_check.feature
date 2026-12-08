# Suite CL23 Identity Check -- verifikasi fix "false GAGAL: serial" (SCP 26 byte 21
# bit 4, TASK_INIT_FAIL_SERIAL) pada App v1.44.6+ (device 1.45.0 juga).
# Urutan: cek App hidup (cmd 12), baca Init Status, factory reset (SCP 109, DESTRUKTIF -
# history/key/config terhapus, DevEui dan SN tetap), baca Init Status lagi, lalu sweep
# EEPROM (page 62 byte [4] boleh 0x5A, sisanya nol). Lulus bila Init Status sesudah reset
# = 0x00 (OK), tanpa "GAGAL: serial". Pakai unit yang SN-nya sudah terprogram.
# Kalau step pertama NG dengan 0xE5: unit masih di Bootloader (SWM SOP bagian 11) -- tulis
# ulang App region lewat suite CL23 OTA dulu, jangan lanjutkan suite ini.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 Identity Check

  Scenario: CL23 Identity Check
    Given get_version: Pastikan App hidup (cmd 12 balas versi). NG 0xE5 = unit masih di Bootloader, tulis ulang App dulu
    And dev_info: Baca Init Status SEBELUM reset (cmd 26) - catat apakah bit serial sudah set
    And factory_outgoing_reset: Factory reset (cmd 109) - DESTRUKTIF, history/key/config terhapus, DevEui dan SN tetap
    And dev_info => dev_info_post: Baca Init Status SESUDAH reset (cmd 26) - harus 0x00 (OK), bukan GAGAL: serial
    Then eeprom_page_sweep: Sweep EEPROM (cmd 110) - page 62 byte 4 boleh 0x5A, page SN dan sesi BL tetap terisi
