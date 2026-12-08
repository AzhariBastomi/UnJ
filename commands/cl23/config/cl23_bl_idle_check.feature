# Suite CL23 BL Idle Check -- kartu Trello RST-03: bootloader idle harus bertahan
# minimal 10 menit tanpa reset sendiri, dalam 3 percobaan.
# Tiap putaran: baca record sesi BL (cmd 108), diam 600 detik TANPA traffic (keepalive
# PING di-pause otomatis oleh step), baca lagi. Lulus bila session_counter dan
# live_session_counter tidak berubah. NG menampilkan selisih dan perkiraan interval reset.
# Syarat: unit di Bootloader (cmd 12 balas 0xE5) dan port CH340 terdeteksi. Read-only.
# Total sekitar 30 menit. Jangan kirim command lain dari UnJ selama suite berjalan.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 BL Idle Check

  Scenario: CL23 BL Idle Check
    Given bl_idle_check => bl_idle_check_1: Putaran 1 - cek 108, idle 10 menit tanpa traffic, cek 108 lagi (lulus bila counter tidak naik)
    And bl_idle_check => bl_idle_check_2: Putaran 2 - ulangi cek idle 10 menit
    Then bl_idle_check => bl_idle_check_3: Putaran 3 - ulangi cek idle 10 menit
