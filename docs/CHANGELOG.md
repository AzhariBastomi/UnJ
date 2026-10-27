# Changelog UnJ

Semua perubahan dicatat di sini, entri terbaru di atas (lihat CLAUDE.md aturan 5).
Riwayat sebelum v1.9.0 ada di `git log` — pesan commit v1.2.0–v1.8.1 terpotong di
tanda `->` karena bug `.bat` lama.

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
