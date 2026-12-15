# Suite CL23 KG200Z Provisioning Guard -- uji kartu Trello PROV-16 sisi firmware: tulis provisioning (di sini SET_DEV_CLASS, cmd 0x15)
# harus DITERIMA (ACK) saat unit nonaktif dan DITOLAK (NAK) setelah unit diaktifkan (sesi/radio LoRaWAN sibuk).
# Di app Android jalur NAK-saat-aktif tidak bisa dipicu. Alur aktivasi sama dengan Join 2 (user_set_config, tanpa mock).
# Perlu gateway/LNS supaya sesi terbentuk. Menulis Class A ke unit (bench). Berakhir dengan reset config -> nonaktif.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z Provisioning Guard

  Scenario: CL23 KG200Z Provisioning Guard
    Given user_reset_config: Reset konfigurasi user ke default (nonaktif)
    Then user_get_config: Pastikan Activation = Deactivated
      | Activation | Deactivated |
    And expect_ack_set_dev_class: Unit nonaktif - tulis provisioning harus ACK
    And rtc_set: Sinkronisasi RTC device ke waktu PC
    And sensor_data: Baca data mentah sensor
    And user_set_config: Aktifkan unit (activation, counter, alarm, submit rate, timezone, msg type)
      | tunggu | 5 |
    Then user_get_config_post_set: Pastikan Activation = Activated
      | Activation | Activated |
    And dev_info: Catat status join/sesi
    And expect_nak_set_dev_class: Unit aktif - tulis provisioning harus NAK
    Then user_reset_config => user_reset_config_akhir: Kembalikan unit ke nonaktif
