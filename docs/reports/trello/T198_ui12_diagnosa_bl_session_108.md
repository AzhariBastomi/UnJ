# Laporan QA UI-12 (#198): [P2][APP] UI-12 - Diagnosa: BL session 108 + chip id 30 (GAP-21)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/z0lBNkXO |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Diagnosa membaca BL_GET_SESSION (108, 18 B di App / 21 B di Bootloader) dan chip id (30) dengan decode benar sebagai InfoStep.

## Hasil yang terbukti

- Suite jig "CL23 KG200Z BL Session": **PASS** (2026-12-15).
- Dari Bootloader (setelah SCP 5): payload 21 B, byte[17] = 02 (BOOTLOADER), byte[18:21] = live session counter `5a 00 00` (= 90).
- Sesudah BL Goto App (ACK): App v2.1.0 / BL v2.0.0.
- Dari App: payload 18 B, byte[17] = 01 (APP).
- Di Android (dilaporkan penguji, APK 1.14.0): Diagnosa 13 step Passed; cmd 30 -> 2 B "Chip ID A000"; cmd 108 -> 18 B (layout App), "Sesi BL App | 80x boot".

## Sebagian / catatan

- Chip id (cmd 30) terbukti di Android ("Chip ID A000"); belum ada step chip id di suite jig BL Session.

## UNVERIFIED (belum terbukti)

- Tampilan InfoStep di layar Diagnosa (hanya log yang dilihat).
- Jalur gagal-baca ("Tidak terbaca") belum dipicu; hanya tercakup unit test.
- Decode payload 21 B dari bootloader di app Android dan unit test decode 108 belum dijalankan di sesi ini.

## GD32-E22

Belum diuji.

## Catatan

cmd 39 (DEV_GET_PROFILING) sengaja tidak dipakai di kode app (digerbangi build firmware), jadi bagian "39 bila build debug" dari acceptance tidak diimplementasikan.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
