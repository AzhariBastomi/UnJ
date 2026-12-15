# Suite CL23 KG200Z FR-01 -- uji kartu Trello #240: SCP 109 factory reset tidak menahan unit di bootloader.
# Urutan: versi -> chip id -> snapshot page 56/58/59/63 -> reset operasional -> sweep + dump page 62/58/59 -> versi lagi (unit harus kembali sebagai App).
# Lulus bila: page 62 diawali ff ff, page 58/59 terisi, get_version terakhir menjawab versi App (bukan NAK E5).
# Destruktif (DevEui & SN tetap). Unit ber-sensor; tanpa sensor reset menjawab NAK defaults ERROR(3) (lihat docs test case).
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z FR-01 Factory Reset

  Scenario: CL23 KG200Z FR-01 Factory Reset
    Given get_version: Catat versi App/BL sebelum reset
    And dev_info: Catat info device sebelum reset
    And get_chip_id: Chip ID EEPROM harus a000 (FR01-09)
    And eeprom_dump_p56 => eeprom_dump_p56_before: Snapshot SEBELUM reset - page 56 byte [4:16] harus sama sesudah reset (FR01-04)
    And eeprom_dump_p58 => eeprom_dump_p58_before: Snapshot SEBELUM reset - SN
    And eeprom_dump_p59 => eeprom_dump_p59_before: Snapshot SEBELUM reset - rekaman boot
    And eeprom_dump_p63 => eeprom_dump_p63_before: Snapshot SEBELUM reset - DevEui
    And factory_outgoing_reset: Reset operasional (SCP 109) - destruktif, DevEui & SN dipertahankan
    And dev_info: Unit harus menjawab sebagai App setelah reset
    And eeprom_page_sweep: Sweep pasca reset - page wipe 0x00, page 62 cursor ff ff, page 57/60/63 ditulis ulang
    And eeprom_dump_p62 => eeprom_dump_p62_after: Page 62 harus diawali ff ff (BOOT_OTA_NO_FRAME), bukan 00 00
    And eeprom_dump_p58 => eeprom_dump_p58_after: Page 58 (SN) harus tetap terisi
    And eeprom_dump_p59 => eeprom_dump_p59_after: Page 59 (rekaman boot) harus tetap terisi
    And eeprom_dump_p56 => eeprom_dump_p56_after: Bandingkan dengan snapshot sebelum - byte [4:16] harus sama
    And eeprom_dump_p63 => eeprom_dump_p63_after: DevEui harus sama dengan sebelum reset
    Then get_version => get_version_after: Unit tetap App, bukan bootloader (tidak NAK 0xE5)
