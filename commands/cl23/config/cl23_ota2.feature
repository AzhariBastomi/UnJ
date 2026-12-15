# Suite OTA CL23 v2 (dulu cl23_ota2.json) -- fw_version tetap diatur lewat
# tombol "OTA Settings" di GUI, disimpan di cl23_ota2.json (sudah
# diperkecil, tidak lagi berisi daftar step). Daftar/urutan step di sini.
# prefix: cl23_ota2

Feature: CL23 OTA v2

  Scenario: CL23 OTA v2
    Given user_reset_config: Reset konfigurasi user ke default
    Then user_get_config: Verifikasi config sudah ter-reset — cek Activation harus Deactivated
      | Activation | Deactivated |
    And app_goto_bl: Reboot device dari App ke mode Bootloader (CMD 0x05, boot reason = IrDA OTA)
    And write_fw: Kirim BL_SET_RDY lalu transfer chunk firmware ke bootloader (resume support)
    And bl_goto_app_ota => bl_goto_app: Perintahkan bootloader lompat ke App (BL_GOTO_APP)
    And get_version: Baca versi App dan Bootloader
    And get_id: Baca Device ID dari memori - validasi set_id
    And get_build_info: Baca board rev dan jenis image (factory / release-debug) sesudah OTA - butuh firmware App yang punya perintah ini
    And get_image_info_file: Cocokkan size + CRC App yang dilaporkan unit (SCP 121) dengan file yang baru di-OTA (butuh firmware App yang punya cmd 121)
    And eeprom_dump_p62_meta: Baca langsung EEPROM page 62 - byte [6] harus 0x5A sesudah OTA App (OTA-01: image meta ter-commit)
