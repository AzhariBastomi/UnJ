# Laporan QA #240: [P1][FW] FR-01 - SCP 109 factory reset leaves the unit stuck in the bootloader

| | |
|---|---|
| Kartu Trello | https://trello.com/c/F6ZyPyUH |
| Status daftar | **Testing** |
| Label | CL23-KG200Z |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Setelah SCP 109 unit harus kembali sebagai App (kursor OTA page 62 dipulihkan ke ff ff), bukan macet di bootloader.

## Hasil yang terbukti

- FR01-01 SCP 109 dengan sensor: **PASS** 2x. ACK sekitar 3 s, unit kembali sebagai App, page 62 = `ff ff 00 00 5a 00`.
- FR01-05 sweep EEPROM: **PASS**. FR01-06 page 58/59/63 identik antar reset: **PASS**.
- Payload 109 "FACT" (`46 41 43 54`) dijawab 5 B `11 00 00 00 00`; SCP 110 terbaca 16 B per page (sweep 0..63).
- Ship state (SCP 118): ACK, page 62 byte[5] = 0x5A, kursor ff ff utuh; baca-ulang page 57/60 cocok 9 dari 9 field.
- Suite "CL23 KG200Z FR-01 EUI": **PASS**. Sebelum 109 JoinEUI = 01..08; sesudah 109 page 63 = DevEUI `43 4c 32 33 26 09 00 03` (tetap) | JoinEUI `00` x8 (default). Unit menjawab GET_DEV_INFO (Joined: No).

## Sebagian / catatan

- FR01-04 (preservasi page 56/58/59/63): page 63 terbukti (DevEUI tetap, JoinEUI di-reset). Preservasi page 56/58/59 masih menunggu suite FR-01 16 step.
- FR01-02 (tanpa sensor): dilaporkan penguji sudah ditest; log belum diterima. Perilaku yang diharapkan: NAK `defaults ERROR(3)` (timeout sensor_wait_for_reset), bukan kegagalan wipe.

## UNVERIFIED (belum terbukti)

- Suite FR-01 Factory Reset (16 step; FR01-04/09): belum dijalankan.
- Suite Power Cycle (FR01-03): belum dijalankan.
- Suite FR-01 OTA (FR01-07, pakai `BL_body_v2.0.0.bin`, bukan file joined): belum dijalankan; percobaan pertama tidak valid (file salah).
- FR01-08 (FIRST_BOOT / backup_clear_all): tidak bisa dari jig, butuh programmer EEPROM atau firmware uji. Perlu keputusan tertulis bila kartu mau ditutup.

## GD32-E22

Tidak berlabel GD32-E22.

## Catatan

Kartu tetap di Testing. Sempat dipindah ke Done lalu dikembalikan karena sisa test belum dijalankan.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
