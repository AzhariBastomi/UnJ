# Suite CL23 KG200Z CMD 9 EUI -- uji kartu Trello #232: SCP 9 (user reset config) mempertahankan JoinEUI dan DevEUI.
# Urutan: set JoinEUI non-default -> page 63 harus berisi -> user reset config (SCP 9) -> page 63 harus sama (JoinEUI tetap, DevEUI tetap).
# Lulus bila: JoinEUI 0102030405060708 masih ada sesudah SCP 9 dan DevEUI (byte 0..7) sama dengan sebelum (bandingkan di log).
# Lawan dari suite FR-01 EUI: di sana SCP 109 mengembalikan JoinEUI ke default, di sini SCP 9 tidak boleh menyentuhnya.
# Unit harus belum aktif (set JoinEUI ditolak NAK 0x0F saat aktif). Tidak perlu sensor.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z CMD 9 EUI

  Scenario: CL23 KG200Z CMD 9 EUI
    Given get_version: Catat versi App/BL
    And lora_set_join_eui_seed: Set JoinEUI non-default 0102030405060708
    And eeprom_dump_p63_join_set => eeprom_dump_p63_before: Sebelum SCP 9 - JoinEUI [8:16] harus terisi, catat DevEUI [0:8]
    And user_reset_config: Reset konfigurasi user (SCP 9)
    Then eeprom_dump_p63_join_set => eeprom_dump_p63_after: Sesudah SCP 9 - JoinEUI harus tetap terisi, DevEUI sama dengan sebelum
