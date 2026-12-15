# Changelog UnJ

Semua perubahan dicatat di sini, entri terbaru di atas (lihat CLAUDE.md aturan 5).
Riwayat sebelum v1.9.0 ada di `git log` — pesan commit v1.2.0–v1.8.1 terpotong di
tanda `->` karena bug `.bat` lama.

## v2.5.0 — 2026-12-15

MINOR: sinkron ulang dengan SWM_Test_Scripts (App/BL v2.0.0, bootloader split; sebelumnya App v1.45.0 / BL v1.6.1).
Detail dan keputusan terbuka: docs/CL23_SWM_Sync_2026-12-15.md. Belum diuji di device fisik.

- commands/cl23/verify_ship_state.py (baru), config/_steps.json, cl23_ship_state.feature: pasangan GET untuk set_ship_state - baca ulang USR_GET_CONFIG + EEPROM page 57 (tx_power, dr, rx1, ADR, class) dan bandingkan dengan nilai yang ditulis. GET_LORA_DATA hanya info (nilai live MAC baru berubah setelah boot/join).
- commands/cl23/eeprom_page_sweep.py, _steps.json, cl23_kg200z_fr01_ota.feature: param expect_cursor (set/sentinel) untuk dump page 62; step "putus" kini NG kalau kursor OTA masih ff ff (transfer tidak jalan), step "after" NG kalau bukan ff ff.
- commands/cl23/config/cl23_kg200z_fr01.feature: suite FR-01 kini 16 step - tambah get_chip_id (FR01-09) dan snapshot page 56/58/59/63 sebelum reset + dump 56/63 sesudahnya (FR01-04; perbandingan manual, belum otomatis).
- commands/cl23/config/cl23_kg200z_ship_state_reboot.feature (baru), verify_ship_state.py, _steps.json: suite "CL23 KG200Z Ship State Reboot" (10 step): SCP 109, baseline page 57, SCP 118, verifikasi EEPROM, power cycle, verifikasi ulang, lalu nilai LIVE MAC (GET_LORA_DATA) via verify_ship_state param live=true (step verify_ship_state_live).
- commands/cl23/config/lora_force_send.py (NAK 0x0F -> pesan sesi LoRaWAN aktif, CMD-22), _steps.json.
- commands/cl23/expect_resp.py (baru), config/cl23_kg200z_provisioning_guard.feature (baru), _steps.json: suite "Provisioning Guard" (PROV-16 sisi firmware, alur aktivasi seperti Join 2 tanpa mock_activation) - tulis provisioning harus NAK saat sesi LoRaWAN aktif, ACK saat nonaktif; step expect_ack/nak_set_dev_class.
- commands/cl23/mock_activation.py: perbaikan bug - RtcSetTime/UserSetConfig/DevGetInfo membalas "OK:<detail>" tapi dicek `!= "OK"`, jadi step selalu NG di langkah RTC. Sekarang `startswith("OK")`.
- commands/cl23/get_image_info.py (param expect_file), _steps.json (get_image_info_file), config/cl23_ota2.feature: suite OTA2 kini diakhiri get_build_info lalu get_image_info_file yang membandingkan size+CRC App dari SCP 121 dengan file yang baru di-OTA (NG kalau 0/0 atau beda). Butuh App firmware dengan cmd 121.
- commands/cl23/eeprom_page_sweep.py (param expect_data zero|nonzero), _steps.json (eeprom_dump_p16*), cl23_kg200z_history_clear.feature: seed Des 2026 mendarat di EEPROM page 16 (slot 2 = bulan 3/6/9/12), bukan page 0; suite kini cek page 16 berisi data sebelum clear dan nol sesudahnya (#244/#245).
- commands/cl23/config/cl23_kg200z_fr01_eui.feature (baru, 6 step), eeprom_page_sweep.py (param expect_eui), _steps.json (lora_set_join_eui_seed, eeprom_dump_p63_join_set/_join_default): SCP 109 mempertahankan DevEUI (page 63 byte 0..7) tetapi JoinEUI (byte 8..15) kembali ke default; sebelumnya tidak teruji karena JoinEUI unit sudah nol (LIFE-21, #240).
- commands/cl23/config/cl23_kg200z_bl_session.feature (UI-12, 6 step), cl23_kg200z_cmd9_eui.feature (#232, 5 step), cl23_kg200z_lora_sentinel.feature (CMD-22 eksploratif, 5 step), bl_get_session.py (params expect_len/expect_image), _steps.json (bl_get_session_bl/_app).
- commands/cl23/bl_goto_app.py (param skip_gate), _steps.json (bl_goto_app_trusted), cl23_kg200z_bl_session.feature: sesudah SCP 109 kursor OTA = ff ff sedangkan size tetap terisi, sehingga gate jig menolak lompat ke App (REFUSE "frame 0/225") padahal App utuh; suite BL Session memakai step tanpa gate karena unit masuk BL dari App yang sedang jalan.
- commands/cl23/config/cl23_bl_idle_flow.feature: DIHAPUS (tidak dipakai). Step bl_idle_check dan bl_idle_check.py tetap ada.
- commands/cl23/eeprom_page_sweep.py (param expect_meta_committed), _steps.json (eeprom_dump_p62_meta), cl23_ota2.feature: step akhir baca page 62 byte[6] = 0x5A sesudah OTA App (OTA-01); sebelumnya hanya disimpulkan dari gate SCP 121.
- commands/cl23/config/cl23_image_check.feature: DIHAPUS - fungsinya (build info + image info) kini ada di akhir suite OTA2.
- app/_registrations.py, _build_mixin.py, _settings_mixin.py, _test_mgmt_mixin.py, ui/dialogs/add_test.py: prefix cl23_kg200z_fr01_ota ditambahkan ke daftar suite OTA, sehingga tombol 'OTA Settings' (bukan 'Commissioning') muncul untuk suite FR-01 OTA.
- commands/cl23/get_chip_id.py (baru), config/_steps.json: step get_chip_id (cmd 30, 2 byte alamat EEPROM + NOR id; harus a000 di build App).
- commands/cl23/config/cl23_kg200z_power_cycle.feature (baru), _steps.json power_cycle: uji FR01-03 - popup countdown LEPAS lalu PASANG power setelah SCP 109, lalu cek App + page 62 ff ff.
- commands/cl23/config/cl23_kg200z_fr01_ota.feature/.json (baru), bl_write_firmware_v2.py (param stop_after_frames), _steps.json write_fw_interrupt: uji FR01-07 - transfer OTA BL diputus sengaja, lalu SCP 109, cursor page 62 harus kembali ff ff. Pilih BL_body_v2.0.0.bin di OTA Settings.
- commands/cl23/config/_steps.json: factory_outgoing_reset diberi no_retry=true dan timeout_s=60. Tanpa ini runner mengulang step tiap ~18 dtk dan cmd 109 (destruktif) terkirim 4x saat unit tanpa sensor (device menunggu sensor sampai ~30 dtk).
- commands/cl23/config/cl23_kg200z_fr01.feature, cl23_kg200z_history_clear.feature (baru), config/_steps.json: suite uji kartu Trello KG200Z #240 (SCP 109, page 62 ff ff, unit kembali App) dan #244/#245 (SCP 122 hanya hapus page 0..23, page 56/57/60/63 tetap); step baru eeprom_dump_p<N> dan backup_write_usage_seed. Belum dijalankan di unit. Detail test case: Project claude/ doc Test Case KG200Z.
- commands/cl23/clear_history.py (baru), base.py, lib/serial_comm.py, config/_steps.json: command USR_HISTORY_CLEAR (122 / 0x7A) dan step clear_history; hapus EEPROM page 0..23, bukan factory reset.
- commands/cl23/eeprom_page_sweep.py: pasca SCP 109 page 62 dinilai cursor OTA FF FF (sentinel BOOT_OTA_NO_FRAME; 00 00 bukan sentinel dan membuat bootloader menolak App utuh); page 57 masuk REWRITTEN (ditulis ulang tiap boot), tidak lagi dituntut 0x00. Self-check diperbarui.
- commands/cl23/backup_read_usage.py dan backup_write_usage.py: slot history adalah pulsa mentah, pembagi dari resolusi counter (USR_GET_CONFIG byte 9: 1L 1000, 10L 100, 100L 10, 0.1L 10000), bukan selalu 100 (salah di sync 2026-10-26 untuk resolusi selain 10L). Baca: hari lalu bulan dalam satu run, slot 0xFFFFFFFF dilewati, NAK tidak menghentikan range berikut. Tulis: NG bila resolusi tak terbaca atau nilai di luar u32.
- commands/cl23/bl_tools.py dan bl_write_firmware_v2.py: OTA Bootloader mengenal bootloader split v2.0.0. check_bl_layout menolak sebelum erase bila bentuk image tak cocok dengan BL terpasang (BL 2.0.0 atau lebih baru hanya body 28672 B, BL lama hanya combined 32768 B); check_bl_crc_tag menerima 28672 dan 32768 B. Self-check ditambahkan.
- commands/cl23/get_build_info.py: image_kind 2 = migration dikenali.
- commands/cl23/lora_force_join.py: byte status [0] diperiksa dulu; 0xE6 (recovery window, baterai di bawah 5 persen, jam device maju) kini NG, dulu terbaca join dipicu. Timeout 10 s, satu kali kirim.
- commands/cl23/lora_get_config.py: TX power, DR, RX1 delay bernilai 0xFF ditampilkan not ready; AppKey dan NwkKey (selalu nol dari device) ditampilkan redacted dan cek NwkKey sama AppKey hanya jalan bila keduanya non-nol.
- commands/cl23/lora_get_last_submit_time.py: nilai dibaca sebagai jam dinding device (zona dari USR_GET_CONFIG), menampilkan usia dan fresh atau stale (toleransi 120 s); epoch 0 atau 0xFFFFFFFF = belum pernah submit; param require_fresh opsional.
- commands/cl23/sensor_calibration.py: SENSOR_RESET_CONFIG (cmd 3) sekali sebelum loop (param sensor_reset); USR_RESET_CONFIG (cmd 9) opsional lewat user_reset, default mati.
- commands/cl23/mock_activation.py: indeks DEV_GET_INFO salah (membaca byte 18/19 = last uplink OK dan uplink retry); kini memakai flag ever_joined dan last_uplink_success hasil parse DevGetInfo.
- commands/cl23/irda_disable.py dan lib/serial_comm.py: balasan 0xFE tunggal (device menutup sesi IrDA) dianggap sukses, satu kali kirim.
- commands/cl23/config/cl23_set_config_lora.feature: lora_set_adr dipindah sebelum lora_set_config (selama ADR ON, stack menimpa DR dan TX power).
- commands/cl23/factory_outgoing_reset.py: docstring page 57 dan 62 disesuaikan.
- docs: CL23_Command_Reference.docx (cmd 122, history pulsa, OTA BL split), CL23_OTA_Setup_Guide.docx (bentuk file BL), CL23_SWM_Sync_2026-12-15.md, CLAUDE.md catatan sinkron.

Sebelumnya (commit 1b4e7d4, belum dirilis saat itu, ikut rilis ini):

- commands/cl23/config/cl23_bl_idle_flow.feature: suite baru RST-03 sekali klik (app_goto_bl, bl_get_session, bl_idle_check x3, bl_goto_app); masuk Bootloader otomatis dan kembali ke App di akhir. Total sekitar 31 menit.
- commands/cl23/config/cl23_bl_idle_check.feature: dihapus, digantikan cl23_bl_idle_flow.feature.
- controllers/keepalive.py dan app/_build_mixin.py: LED keepalive jadi oranye saat PING di-pause (sebelumnya tertahan hijau dari ping terakhir, menyesatkan saat bl_idle_check).
- docs/reports/trello/ (baru, 10 laporan + README.md): laporan QA per kartu SWM-CL23 (2 Done, 8 Testing) - hasil jig/Android yang terbukti, UNVERIFIED, status GD32-E22. Trello tidak bisa menyimpan file, kartu hanya menunjuk ke sini.

## v2.4.0 — 2026-12-08

MINOR: suite baru untuk verifikasi fix false GAGAL serial (device 1.45.0) + bugfix koneksi ch340.

- push_all.bat dan release_main.bat: push ke GitLab tidak lagi membawa tag (hapus --follow-tags dan git push gitlab tag); tag hanya ke GitHub (origin). Aturan dicatat di CLAUDE.md bagian Dua remote.
- commands/cl23/config/cl23_identity_check.feature: suite baru (get_version, dev_info, factory_outgoing_reset, dev_info_post, eeprom_page_sweep) untuk memeriksa Init Status bit serial sebelum dan sesudah SCP 109; get_version di depan memastikan App hidup (0xE5 = masih di Bootloader).
- commands/cl23/bl_idle_check.py: step baru BLIdleCheck (RST-03). Baca cmd 108, idle idle_s detik (default 600) dengan keepalive PING di-pause, baca lagi; NG bila session_counter atau live_session_counter naik. Read-only; punya self-check untuk logika penilaian.
- commands/cl23/config/cl23_bl_idle_check.feature: suite baru, 3 putaran bl_idle_check (sekitar 30 menit).
- commands/cl23/config/_steps.json: step bl_idle_check (no_retry, timeout_s 900, idle_s 600).
- lib/test_modules.py dan lib/loaders/cl23.py: field timeout_s per step (dibaca TestController, sebelumnya tidak pernah terisi) supaya step panjang tidak dipaksa lanjut di batas default 600 detik.
- lib/test_log.py: modul baru, log tiap eksekusi step (test point, nama test, command, OK atau NG, durasi, balasan lengkap) ke console dan ke logs/test_YYYY-MM-DD.log (ter-ignore lewat *.log). Gagal menulis log tidak menggagalkan test.
- controllers/test_controller.py dan app/_app.py: _try_once memanggil log_step (tiap retry tercatat); App mengisi controller.project_fn dengan nama project aktif.
- config/bexa.json: port_windows fallback BEXA diganti COM4 -> COM99 (placeholder). serial_manager._resolve_port melewati port tetap milik koneksi lain, jadi CH340 yang kebetulan dapat COM4 dilaporkan NG. BEXA tetap dicari lewat nama device; isi port aslinya lewat dialog BEXA Settings.
- lib/serial_comm.py: pesan NAK 0xE5 kini menyebut unit masih di Bootloader dan perlu tulis ulang App region (SWM device_flows_sop.md bagian 11); sebelumnya hanya 'command tidak dikenal'.
- app/_constants.py: APP_VERSION 2.3.0 -> 2.4.0.

## v2.3.0 — 2026-12-07

MINOR: sinkron ulang dengan SWM_Test_Scripts (App v1.45.0 / Bootloader v1.6.1; sebelumnya v1.41.0 / v1.5.0).
Detail dan daftar keputusan terbuka: docs/CL23_SWM_Sync_2026-12-07.md.

- commands/cl23/base.py: CmdId baru 118 USR_SET_SHIP_STATE, 119 WRITE_IMAGE_META, 120 GET_BUILD_INFO, 121 GET_IMAGE_INFO.
- lib/serial_comm.py: nama command 118-121 ditambahkan ke peta log TX.
- lib/serial_comm.py: parser CL23 mengenali penolakan 1 byte 0xE2 / 0xE4 / 0xE5 (SWM Env.py SCP_RESP_*) sebagai NAK, bukan timeout.
- commands/cl23/get_build_info.py (baru): command GetBuildInfo (board rev + jenis image), cek opsional board_rev / image_kind.
- commands/cl23/get_image_info.py (baru): command GetImageInfo (versi/size/CRC App dan Bootloader), cek opsional app_version / bl_version.
- commands/cl23/write_image_meta.py (baru): command WriteImageMeta (page 59 pasca flash SWD); CRC-32/MPEG-2 atas seluruh file termasuk tag; verifikasi page 59 dan page 62 byte 6.
- commands/cl23/set_ship_state.py (baru): command SetShipState (config user + radio atomik), verifikasi page 62 byte 5 = 0x5A.
- commands/cl23/bl_tools.py: check_bl_crc_tag(), check_app_for_bl_ota() dan MIN_APP_FOR_BL_OTA = 1.44.2.
- commands/cl23/bl_write_firmware_v2.py: region bl cek tag CRC + gate versi App sebelum erase (param allow_old_app), resume BL didukung, blok skip lama dihapus.
- commands/cl23/bl_goto_app.py: pesan NAK dijelaskan.
- commands/cl23/eeprom_page_sweep.py: halaman wajib-nol 0..23,28,54,55,57,61; page 62 dicek lewat page62_wiped() (byte 4 boleh 0x5A).
- commands/cl23/dev_set_id.py: SN wajib tepat 16 karakter ASCII printable (dulu dipotong/NUL-pad diam-diam).
- commands/cl23/factory_outgoing_reset.py: docstring diperbarui.
- commands/cl23/config/_steps.json: step get_build_info, get_image_info, write_image_meta, set_ship_state (dua terakhir no_retry).
- commands/cl23/config/commissioning.json: join_eui menjadi 0000000000000000 (client mandate SWM); blok write_image_meta (App_v1.45.0.bin, BL 1.6.1), get_image_info (1.45.0 / 1.6.1) dan set_ship_state (nilai batch SWM, DR 1 sesuai SOP; rx1_ms 1000 default LoRaWAN).
- commands/cl23/config/cl23_image_check.feature, cl23_post_swd_flash.feature, cl23_ship_state.feature (baru): suite untuk step 118-121.
- commands/cl23/bl_tools.py: parse_pkg() + read_fw() - paket unified SWMPKG01 (.pkg, header 64 B + BL 32 KiB + App): verifikasi magic, CRC payload, CRC region App, tag BL; region diambil sesuai suite (app / bl). check_fw_size dan check_bl_crc_tag ikut membaca lewat read_fw.
- commands/cl23/bl_write_firmware_v2.py, bl_write_firmware.py, bl_prepare.py: file firmware boleh .bin atau .pkg (baca lewat read_fw).
- commands/cl23/write_image_meta.py: fw_path boleh .pkg (region App + versi BL dari header).
- ui/dialogs/json_field_dialog.py: dialog pilih firmware menerima *.pkg.
- lib/flasher.py: Stm32Flasher menerima .pkg (flash ST-Link): header 64 B dibuang, region dipilih dari alamat (0x08000000 = Bootloader, 0x08008000 = App), alamat lain ditolak. Sebelumnya .pkg akan tertulis mentah dan merusak bootloader.
- push_branches.bat (baru): push branch aktif saja ke origin dan gitlab (tanpa force, tanpa tag, konfirmasi y, dijalankan user).
- .gitignore: *.pkg di-ignore seperti *.bin.
- firmware/WaterMeter: App_v1.45.0.bin, BL_v1.6.1.bin, BL_v1.6.1_App_v1.45.0_joined.bin disalin dari SWM Assets (di-ignore git, lokal saja).
- docs/CL23_Command_Reference.docx: seksi 2.36-2.39, tabel ID command, 2.29 (SN 16 karakter), 3.5 (pre-check BL OTA).
- docs/CL23_OTA_Setup_Guide.docx: catatan OTA Bootloader (tag CRC, App minimal v1.44.2, resume).
- docs/CL23_SWM_Sync_2026-12-07.md (baru): laporan sinkron.
- CLAUDE.md: catatan sinkron SWM terakhir menjadi 7 Desember 2026.

## v2.2.0 — 2026-11-23

MINOR: device baru **1SJ LCU** (SCP bootloader lewat DALI Bridge), berdasarkan docs repo `1sj-lcu`
(`CONTEXT.md`, `Docs/DALI_COMMUNICATION.md`, `CommissioningCommands/`). Detail: docs/1SJ_Integration.md.

- commands/1sj/base.py: `SJ1Command` + `build_frame()` frame SCP 1SJ (LEN=0xFF tanpa EXT_LEN untuk BL_FW_DATA),
  `xfer()` sendiri yang membaca byte mentah `0xE0`-`0xE6` jadi pesan diagnosa (parser CL23 membuangnya)
- commands/1sj/ping.py, bl_get_info.py, bl_get_commissioning.py, bl_goto_app.py: ping jalur DALI pair, BL_GET_INFO (106,
  NG bila ABI/write base tidak cocok), baca commissioning (105, key tidak ditampilkan), BL_GOTO_APP (102)
- commands/1sj/bl_write_firmware.py: OTA app 100/101 (header 0x200 + body, 512 B/frame, progress). BL_SET_RDY 12 B
  (version 4 B) dan frame gagal diulang - beda dari LcuOtaUpdate.py (version 3 B, frame gagal terlewat)
- commands/1sj/config: `_steps.json`, suite `1sj_check.feature`, `1sj_ota.feature` + `1sj_ota.json` (pilih firmware)
- lib/loaders/sj1.py: auto-discover suite 1SJ (pola lean CL23); lib/loaders/__init__.py, lib/test_loader.py
  (`load_test` untuk `1sj_*:`), lib/project.py (project `1sj_*`), ui/dialogs/add_test.py (baris suite 1SJ)
- app/_registrations.py: tombol "1SJ OTA Settings"; config/config.json: koneksi `uart` (USB-TTL FTDI "USB Serial", 115200) dipakai bersama 1SJ: ditambah parser cl23 crc32mpeg2; tidak ada koneksi terpisah `sj1`
- commands/flash/config/1sj.json + 1sj.feature: flash ST-Link 1SJ (combined / boot / app, file kosong)
- lib/serial_manager.py: `_resolve_port()` tidak lagi mencomot port tetap (`port_windows`/`port_linux`) milik koneksi lain, dan
  `connect()` tidak jatuh ke `SerialComm.find_port()` bila scan nama kosong
- commands/1sj/base.py: `xfer` coba connect sekali bila putus dan pesan NG memuat alasan buka port + daftar port tersedia
- app/_app.py: log auto-connect tidak menampilkan port sembarang untuk koneksi tanpa `device_name`
- docs/1SJ_Integration.md, CLAUDE.md: dokumentasi integrasi + baris tabel dokumen terkait; CLAUDE.md aturan 2: penamaan branch sesuai jenis perubahan (variabel `BRANCH` di template `.bat`)
- commit_session.bat: membuat branch `feature/1sj-lcu` dari branch aktif sebelum commit
- app/_constants.py: APP_VERSION 2.1.0 -> 2.2.0 (MINOR: device 1SJ baru; v2.1.0 belum pernah di-tag, ikut commit yang sama)

## v2.1.0 — 2026-11-11

MINOR: sinkron ulang dengan SWM_Test_Scripts (firmware app v1.37.1 -> v1.41.0, bl v1.3.7
-> v1.5.0). Fitur baru firmware: **silent mode** (undervoltage, rail baterai <~3V) — belum
ada di jig sebelumnya. Detail: docs/CL23_SWM_Sync_2026-11-11.md.

- commands/cl23/base.py: `_normalize_framed_status()` kenali frame NAK + reason byte
  (13-byte frame, payload 2 byte `[0x0F][reason]`). Reason `0xE7` (silent mode) dibaca
  jadi pesan `SILENT MODE ACTIVE` di SEMUA command sekaligus (root cause, bukan per
  command) — sebelumnya payload 2 byte lolos sebagai "data valid" jadi salah baca untuk
  cmd yang bisa di-NAK dengan reason (termasuk `FORCE_JOIN_LORA`). Tambah helper
  `is_silent_hold()` untuk caller OTA
- commands/cl23/dev_get_info.py: baca byte silent-mode baru (byte absolut [26], app
  v1.38.0+) dan tampilkan di detail. `_layout()` diperbaiki — payload 27 byte sekarang
  SELALU dibaca sebagai layout Ohm + silent byte, bukan layout mOhm lama (SWM sendiri
  sudah tidak mendukung layout mOhm itu lagi)
- commands/cl23/bl_tools.py: `get_ota_progress()` ikut baca & return byte silent-mode
  bootloader (byte ke-11 payload BL_GET_OTA_PROGRESS, bl v1.4.0+)
- commands/cl23/bl_write_firmware_v2.py: BL_SET_RDY dan tiap chunk BL_FW_DATA yang
  di-NAK karena silent mode di-HOLD & di-retry frame yang sama (polling BL_GET_OTA_PROGRESS
  tiap 10 detik, budget 30 menit per run) — bukan dihitung gagal, karena device tidak
  menulis apa pun saat menolak begini. Sebelumnya transfer langsung gagal/di-retry sebagai
  error biasa kalau baterai jig turun di tengah OTA
- app/_constants.py: APP_VERSION 2.0.0 -> 2.1.0 (MINOR: dukungan protokol silent mode)

## v2.0.0 — 2026-10-27

MAJOR: device TM81 diganti nama jadi CL23 di seluruh repo. Module name `tm81:*` /
`tm81_*:*` jadi `cl23:*` / `cl23_*:*`, jadi sequence lama yang masih memakai `tm81` tidak
bisa di-load lagi.

- Rename TM81 → CL23: folder `commands/tm81` → `commands/cl23`, `lib/loaders/tm81.py` →
  `cl23.py`, `tests/tm81_test.py` → `cl23_test.py`, suite `tm81_*.feature/json` →
  `cl23_*`, `commands/flash/config/tm81.*` → `cl23.*`, docs `TM81_*` → `CL23_*`
- Isi file ikut diganti (class `TM81Command`/`TM81Parser`/`TM81OtaTestSource` → `CL23…`,
  parser config `"cl23"`, prefix project, label, `tasks.json`, isi .docx); referensi
  repo eksternal `tm81-command-tester` dan file firmware .bin tidak diubah
- Project yang dikirim ke DB sekarang `cl23` (dulu `tm81`)
- lib/loaders/cl23.py: FOTA multi-device untuk suite OTA App/BL saja (`cl23_ota`, `cl23_ota2`,
  `cl23_ota_bl`). Semua adapter CH340 di-scan di awal run, tiap step jalan paralel per port,
  device yang NG digugurkan dari step berikutnya, expect dicek per device, progress =
  device paling lambat. Opt-out: commissioning.json `"ota": {"multi_device": false}`
- lib/serial_manager.py: `connect_all_ports()` (koneksi turunan `ch340@COMx`), `clones()`,
  `_scan_ports_by_name()`
- controllers/keepalive.py: pause/resume berhitung (aman dipanggil banyak thread), ping
  juga ke adapter tambahan
- controllers/test_controller.py: reset state multi-device saat Start baru / Run individual
- tools/check_ota_multi.py: self-check multi-device tanpa hardware
- docs/CL23_OTA_Setup_Guide.docx: bagian baru FOTA Multi-Device
- CLAUDE.md: aturan 5 — dokumentasi wajib diperbarui setiap perubahan; changelog di
  `docs/CHANGELOG.md`, tabel dokumen terkait per jenis perubahan
- docs/CHANGELOG.md: file baru, dimulai dari v1.9.0
- Root repo: hapus 12 file sampah untracked (`1.2.0` … `1.8.1`, `57)`, `tm81_reliability`)
  sisa bug redirect di `.bat` lama

## v1.9.0 — 2026-10-26

Sinkron jig CL23 dengan SWM_Test_Scripts dan firmware app v1.37.1
(detail: `docs/CL23_SWM_Sync_2026-10-26.md`).

- user_set_config: payload 12 byte + `rollover_register` 4..8 (frame 11 byte di-NAK
  firmware baru), helper `build_payload()`
- reliability_f07: set config pakai `build_payload()`, frame 10 byte lama di-NAK
- user_get_config: baca rollover [15], counter_res 0.1L, msg_type Half confirmed,
  alarm bit 2 = sensor calibration failed
- user_get_config.to_m3: konversi counter ke m³ sesuai SWM (rumus lama salah 100×
  untuk 1L/100L), dipakai juga user_last_usage dan popup lib/loaders/cl23.py
- backup_read_usage: kirim day+month+year 3 byte, selalu bagi 100, bulanan mulai
  offset 0, NAK = tidak ada history
- backup_write_usage: header day/month/year juga di mode bulanan, pembulatan
  `round(v*100)`, validasi tanggal
- factory_outgoing_reset: timeout 3 s → 30 s seperti SWM, doc boot reason NORMAL
- eeprom_page_sweep: page 54/55 berisi key yang di-NAK ditandai protected
- Command baru: profiling_get_data (0x27, debug build), user_set_battery_usage (116,
  debug build), set_irda_always_on (117, butuh app ≥ v1.37.1) + step di `_steps.json`
- commissioning.json: field Rollover Register, opsi 0.1 L dan Half confirmed
- lib/serial_comm.py: nama command baru di log TX
- CLAUDE.md: template `.bat` pakai EnableDelayedExpansion (pesan commit tidak
  terpotong lagi)
- docs: CL23_Command_Reference.docx diperbarui, laporan CL23_SWM_Sync_2026-10-26.md
- push_all.bat, release_main.bat: bawaan sesi 2026-10-13 yang belum ter-commit
