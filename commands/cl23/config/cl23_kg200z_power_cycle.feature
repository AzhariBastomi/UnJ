# Suite CL23 KG200Z Power Cycle -- uji FR01-03 kartu Trello #240: setelah SCP 109 dan cold boot
# (baterai/power dilepas lalu dipasang) unit harus boot ke App, bukan bootloader.
# Ada popup countdown 30 dtk: LEPAS power dulu, popup berganti PASANG di setengah waktu.
# Lulus bila get_version setelah power cycle menjawab App dan page 62 tetap ff ff.
# Destruktif (DevEui & SN tetap). Pakai unit ber-sensor.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z Power Cycle

  Scenario: CL23 KG200Z Power Cycle
    Given get_version: Catat versi App/BL sebelum reset
    And factory_outgoing_reset: Reset operasional (SCP 109) - destruktif, DevEui & SN dipertahankan
    And dev_info: Unit harus menjawab sebagai App setelah soft reset
    And power_cycle: Ikuti popup - LEPAS lalu PASANG baterai/power (cold boot)
    And get_version => get_version_cold: Setelah cold boot unit harus App (tidak NAK 0xE5, tidak terjebak bootloader)
    And dev_info => dev_info_cold: Unit hidup normal setelah cold boot
    And eeprom_dump_p62 => eeprom_dump_p62_cold: Page 62 tetap ff ff (cursor OTA sentinel)
    Then eeprom_page_sweep: Sweep pasca cold boot - page wipe 0x00, page preserved terisi

