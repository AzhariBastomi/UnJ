# Suite CL23 KG200Z Ship State Reboot -- bukti ship state (SCP 118) tersimpan DAN dipakai MAC setelah unit reboot.
# Urutan: reset 109 (kondisi pabrik) -> baseline page 57 -> SCP 118 -> verifikasi EEPROM -> POWER CYCLE ->
#         verifikasi EEPROM lagi -> nilai LIVE MAC (GET_LORA_DATA) harus = nilai yang ditulis.
# Destruktif (SCP 109). Unit ber-sensor. Saat popup muncul: lepas baterai, pasang lagi, tunggu unit menyala.
# Setelah suite ini unit berstatus ship state; jalankan SCP 109 lagi sebelum suite FR-01 / sweep expect_wipe.
# Nilai ship state dari commissioning.json -> set_ship_state.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z Ship State Reboot

  Scenario: CL23 KG200Z Ship State Reboot
    Given get_version: Catat versi App/BL, harus App
    And factory_outgoing_reset: Reset operasional (SCP 109) - kondisi pabrik, config kembali default
    And eeprom_dump_p57 => eeprom_dump_p57_before: Baseline page 57 SEBELUM ship state (default: dr 2, rx1 5000, ADR on, class A)
    And set_ship_state: Tulis ship state atomik (SCP 118) - verifikasi page 62 byte 5 = 0x5A
    And verify_ship_state: Config tersimpan di EEPROM (page 57 + user config)
    And power_cycle: Popup lepas/pasang baterai - reboot dingin
    And get_version => get_version_cold: Unit hidup lagi sebagai App
    And verify_ship_state => verify_ship_state_cold: Ship state di EEPROM tetap ada setelah reboot
    And verify_ship_state_live: Nilai LIVE MAC (dr, tx_power, rx1, ADR) harus mengikuti ship state setelah boot
    Then eeprom_dump_p62 => eeprom_dump_p62_cold: Page 62 tetap ff ff ... 5a 5a (kursor utuh, ship commit ada)
