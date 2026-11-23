# Changelog UnJ

Semua perubahan dicatat di sini, entri terbaru di atas (lihat CLAUDE.md aturan 5).
Riwayat sebelum v1.9.0 ada di `git log` — pesan commit v1.2.0–v1.8.1 terpotong di
tanda `->` karena bug `.bat` lama.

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
