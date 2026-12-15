# Suite CL23 Ship State -- set state kirim ke customer (config user + radio atomik) SETELAH factory outgoing reset.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 Ship State

  Scenario: CL23 Ship State
    Given set_ship_state: Tulis ship state atomik - verifikasi page 62 byte 5 = 0x5A
    Then verify_ship_state: Baca-ulang config di unit (user + LoRa) dan bandingkan dengan nilai yang ditulis
