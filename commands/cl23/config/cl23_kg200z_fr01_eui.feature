# Suite CL23 KG200Z FR-01 EUI -- uji LIFE-21 / #240: SCP 109 mempertahankan DevEUI, JoinEUI kembali ke default.
# Urutan: set JoinEUI non-default -> page 63 harus berisi -> reset operasional (SCP 109) -> page 63: JoinEUI nol, DevEUI tetap terisi.
# Lulus bila: sebelum reset JoinEUI = 0102030405060708; sesudah reset JoinEUI = 00..00 dan DevEUI (byte 0..7) sama dengan sebelum (bandingkan di log).
# Destruktif (butuh sensor; DevEUI & SN tetap). Unit harus belum aktif (set JoinEUI ditolak NAK 0x0F saat sesi/aktif).
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z FR-01 EUI

  Scenario: CL23 KG200Z FR-01 EUI
    Given get_version: Catat versi App/BL
    And lora_set_join_eui_seed: Set JoinEUI non-default 0102030405060708
    And eeprom_dump_p63_join_set => eeprom_dump_p63_before: Sebelum reset - JoinEUI [8:16] harus terisi, catat DevEUI [0:8]
    And factory_outgoing_reset: Reset operasional (SCP 109) - destruktif
    And dev_info: Unit harus menjawab sebagai App setelah reset
    Then eeprom_dump_p63_join_default => eeprom_dump_p63_after: Sesudah reset - JoinEUI harus nol, DevEUI sama dengan sebelum
