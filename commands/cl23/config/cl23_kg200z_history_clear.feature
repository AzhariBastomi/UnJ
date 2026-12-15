# Suite CL23 KG200Z SCP 122 -- uji kartu Trello #244/#245: USR_HISTORY_CLEAR hanya hapus EEPROM page 0..23.
# Urutan: isi history -> snapshot page 56/57/60/63 -> clear_history (122) -> page 0/23 harus nol -> snapshot ulang.
# Lulus bila: page 16 berisi data sebelum clear, lalu page 0/16/23 nol setelah clear; page 56/57/60/63 IDENTIK dengan snapshot sebelum (bandingkan manual di log).
# Perlu App v2.1.0+ (di firmware lama / bootloader cmd 122 dijawab NAK 0xE5).
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z History Clear

  Scenario: CL23 KG200Z History Clear
    Given backup_write_usage_seed: Isi history bulan ini dengan nilai non-nol
    And eeprom_dump_p16_nonzero => eeprom_dump_p16_before: Page 16 (slot Des 2026, hasil seed) harus berisi data
    And eeprom_dump_p56 => eeprom_dump_p56_before: Snapshot page 56 sebelum clear
    And eeprom_dump_p57 => eeprom_dump_p57_before: Snapshot page 57 sebelum clear
    And eeprom_dump_p60 => eeprom_dump_p60_before: Snapshot page 60 sebelum clear
    And eeprom_dump_p63 => eeprom_dump_p63_before: Snapshot page 63 sebelum clear
    And clear_history: Kirim SCP 122 - harus ACK
    And eeprom_dump_p16_zero => eeprom_dump_p16_after: Page 16 harus nol semua
    And eeprom_dump_p0 => eeprom_dump_p0_after: Page 0 harus nol semua
    And eeprom_dump_p23 => eeprom_dump_p23_after: Page 23 harus nol semua
    And eeprom_dump_p56 => eeprom_dump_p56_after: Harus identik dengan snapshot sebelum
    And eeprom_dump_p57 => eeprom_dump_p57_after: Harus identik dengan snapshot sebelum
    And eeprom_dump_p60 => eeprom_dump_p60_after: Harus identik dengan snapshot sebelum
    And eeprom_dump_p63 => eeprom_dump_p63_after: Harus identik dengan snapshot sebelum
    Then clear_history => clear_history_ulang: Ulangi SCP 122 - tetap ACK, tidak ada efek tambahan
