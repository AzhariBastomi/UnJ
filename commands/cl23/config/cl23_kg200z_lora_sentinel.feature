# Suite CL23 KG200Z LoRa Sentinel (EKSPLORATIF) -- kartu Trello CMD-22 / GAP-27: GET_LORA_DATA mengirim 0xFF untuk TX power/DR/RX1 bila MAC belum siap.
# Belum diketahui apakah kondisi itu bisa dipicu dari jig: di bench nilai selalu normal. Suite ini hanya membaca LoRa config berulang
# tepat setelah power cycle; kalau salah satu bacaan menampilkan "not ready (0xFF)" itu bukti firmware mengirim sentinel.
# Hasil "semua normal" BUKAN bukti gagal dan BUKAN bukti lulus: sentinel tidak terpicu.
# Read-only. Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z LoRa Sentinel

  Scenario: CL23 KG200Z LoRa Sentinel
    Given get_version: Catat versi App/BL
    And power_cycle: Popup lepas/pasang baterai - reboot dingin
    And lora_get_config => lora_get_config_1: Bacaan 1 tepat setelah boot - catat TX power/DR/RX1
    And lora_get_config => lora_get_config_2: Bacaan 2
    Then lora_get_config => lora_get_config_3: Bacaan 3
