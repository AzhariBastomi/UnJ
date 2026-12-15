# Suite CL23 BL Idle Flow -- RST-03 sekali klik: App -> Bootloader -> idle check x3 -> App.
# Urutan: app_goto_bl (cmd 5) masuk BL, bl_get_session (cmd 108) pastikan image=2,
# lalu 3 putaran idle 10 menit tanpa traffic (PING di-pause oleh step), terakhir
# bl_goto_app kembalikan unit ke App.
# Syarat: unit sedang di App (cmd 12 balas versi) dan port CH340 terdeteksi.
# Total sekitar 31 menit. Jangan kirim command lain dari UnJ selama suite berjalan.
# Kalau unit sudah di Bootloader, lewati baris app_goto_bl (beri # di depannya).
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 BL Idle Flow

  Scenario: CL23 BL Idle Flow
    Given app_goto_bl: Reboot device dari App ke mode Bootloader (CMD 0x05)
    And bl_get_session: Pastikan sudah di Bootloader (image=2) dan catat session counter awal (cmd 108)
    And bl_idle_check => bl_idle_check_1: Putaran 1 - idle 10 menit tanpa traffic, lulus bila session counter tidak naik
    And bl_idle_check => bl_idle_check_2: Putaran 2 - ulangi cek idle 10 menit
    And bl_idle_check => bl_idle_check_3: Putaran 3 - ulangi cek idle 10 menit
    Then bl_goto_app: Kembalikan unit dari Bootloader ke App (safety gate aktif)
