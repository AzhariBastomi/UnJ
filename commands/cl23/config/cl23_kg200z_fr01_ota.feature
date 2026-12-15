# Suite CL23 KG200Z FR-01 OTA -- uji FR01-07 kartu Trello #240: transfer OTA Bootloader
# DIPUTUS sengaja (cursor resume tersimpan di page 62), lalu SCP 109. Cursor harus kembali
# ke sentinel ff ff dan App utuh tetap boot (bukan terparkir di bootloader).
# Region BL dipakai supaya App tidak ikut tertimpa. Pilih file lewat tombol "OTA Settings":
# BL_body_v2.0.0.bin (28672 B, ada di SWM_Test_Scripts/Assets/Bootloader/release/).
# Device harus di App v1.44.2+ saat mulai. Jangan jalankan bl_goto_app_bl -- transfer tidak dilanjutkan.
# prefix: cl23_kg200z_fr01_ota

Feature: CL23 KG200Z FR-01 OTA

  Scenario: CL23 KG200Z FR-01 OTA
    Given get_version: Catat versi App/BL, harus App
    And bl_unlock: Kirim BL_GOTO_APP 5x (semua NAK = normal) untuk membuka guard OTA Bootloader
    And write_fw_interrupt: Transfer image BL lalu putus sengaja setelah 8 frame - cursor resume tersimpan
    And eeprom_dump_p62_cursor_set: Page 62 sebelum reset - kursor harus berisi frame terakhir (NG kalau masih ff ff = transfer tidak jalan)
    And factory_outgoing_reset: Reset operasional (SCP 109) - resume lama harus terhapus
    And dev_info: Unit harus menjawab sebagai App setelah reset
    And eeprom_dump_p62_sentinel => eeprom_dump_p62_after: Page 62 harus diawali ff ff (BOOT_OTA_NO_FRAME), NG kalau tidak
    And eeprom_page_sweep: Sweep pasca reset - page wipe 0x00, page 62 sentinel OK
    Then get_version => get_version_after: Unit tetap App, bukan terparkir di bootloader

