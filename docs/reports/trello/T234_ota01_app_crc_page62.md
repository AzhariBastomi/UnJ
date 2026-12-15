# Laporan QA OTA-01 (#234): [P1][FW] OTA-01 - App CRC 0/0 sesudah OTA App (page62[6] tidak pernah di-commit)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/l1XgEuzv |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Sesudah OTA region App dari Bootloader, SCP 121 harus melaporkan App size/CRC non-nol dan page 62 byte[6] = 0x5A.

## Hasil yang terbukti

- Suite "CL23 OTA2" satu run penuh (2026-12-15 16:53 sampai 16:58): **PASS**, 0 baris NG.
- Sebelum OTA (Bootloader): BL_GET_OTA_PROGRESS = size 114800, CRC 0xE92DBA71, last frame ff ff. BL_OTA_CLEAR ACK, BL_SET_RDY (114800 / e92dba71) ACK.
- BL_FW_DATA: 225 frame (indeks 0 sampai 224, berurutan), 225 ACK, tanpa NAK.
- Sesudah transfer: last frame 0x00E0 (= 224, jadi 225 dari 225). BL_GOTO_APP ACK; Get Version = App v2.1.0 / BL v2.0.0.
- SCP 121: App v2.1.0, 114800 B, CRC 0xE92DBA71; Bootloader v2.0.0, 32768 B, tag 0x9BFA4774 (bukan 0/0). Sama dengan hitungan dari file joined.
- EEPROM page 62 = `ff ff 00 00 5a 00 5a 00 00 ...`: byte[6] = 0x5A, kursor ff ff.
- SCP 109 mengosongkan byte[6]; layout page 62 tetap (`ff ff 00 00 5a 00`).

## UNVERIFIED (belum terbukti)

- Verdict step pembanding CRC dengan file OTA: tidak tampil di log.
- `ci/check_boot_metadata.py` dan `ci/check_image_info.py` (sisi firmware).
- Catatan app Android (APK 1.14.0): CRC App/Bootloader muncul di halaman FOTA setelah OTA (dilaporkan penguji, tampilan layar; nilai CRC tidak ada di logcat).

## GD32-E22

Belum diuji.

## Catatan

Kartu gabungan #234 dan #235 (duplikat; #235 diarsipkan). Fix firmware di branch `fix/kg200z-ota-metadata-commit-2026-12-08` @ 29a4d6b.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
