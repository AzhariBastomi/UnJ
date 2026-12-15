# Suite CL23 KG200Z BL Session -- uji kartu Trello UI-12: BL_GET_SESSION (cmd 108) dari App dan dari Bootloader.
# Urutan: versi -> App ke Bootloader -> baca sesi (harus 21 B, responder BOOTLOADER) -> kembali ke App -> baca sesi (harus 18 B, responder APP).
# Lulus bila: payload di Bootloader 21 B, di App 18 B. Decode di app Android tetap diuji unit test app.
# Aman: tidak mengubah konfigurasi. Gate OTA jig dilewati karena unit masuk BL dari App yang sedang jalan (tanpa erase); sesudah SCP 109 kursor ff ff + size terisi akan salah dibaca sebagai OTA terpotong. Device harus dalam mode App saat memulai. Perlu App/BL yang punya cmd 108.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 KG200Z BL Session

  Scenario: CL23 KG200Z BL Session
    Given get_version: Catat versi App/BL, harus App
    And app_goto_bl: Reboot ke Bootloader (SCP 5)
    And bl_get_session_bl: Baca sesi BL dari Bootloader - payload harus 21 B, responder BOOTLOADER
    And bl_goto_app_trusted: Lompat kembali ke App (gate jig dilewati: App yang tadi menjawab pasti valid; device tetap memvalidasi image)
    And get_version => get_version_after: Unit kembali sebagai App
    Then bl_get_session_app: Baca sesi BL dari App - payload harus 18 B, responder APP
