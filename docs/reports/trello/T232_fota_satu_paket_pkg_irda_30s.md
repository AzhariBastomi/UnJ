# Laporan QA #232: [P2][OTA] FOTA satu paket .pkg + jendela IrDA 30 s (firmware + app)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/pYjwHNu8 |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Satu halaman FOTA, satu file .pkg berisi App+Bootloader+metadata, jendela IrDA 30 s otomatis, SCP 121 GET_IMAGE_INFO, dan CMD 9 yang mempertahankan EUI/key.

## Hasil yang terbukti

- Suite "CL23 KG200Z CMD 9 EUI": **PASS**. JoinEUI di-set 01..08; page 63 = DevEUI | JoinEUI; SCP 9 ACK; sesudah SCP 9 page 63 identik (DevEUI dan JoinEUI tidak berubah).
- Pembanding: SCP 109 mengembalikan JoinEUI ke default (nol) dan hanya mempertahankan DevEUI.
- SCP 121 (25 B) dari unit: App v2.1.0 114800 B CRC 0xE92DBA71; Bootloader v2.0.0 32768 B tag 0x9BFA4774 (suite OTA2, 2026-12-15).
- FOTA lewat jig (cl23_ota2, App 2.1.0 / Boot 2.0.0) berhasil tanpa langkah angkat device dari operator (dilaporkan penguji). Log jig: SCP menjawab sekitar 30 s setelah SCP 109 dan setelah power cycle tanpa magnet.

## UNVERIFIED (belum terbukti)

- OTA satu file .pkg untuk App dan Bootloader: dilaporkan penguji sudah dicoba (satu file yang sama dipakai untuk cl23_ota_v2 dan cl23_ota_bootloader); log .pkg belum dilampirkan.
- Perilaku saat jendela 30 s habis: tidak diuji terpisah (jig ping terus-menerus, sehingga tidak dikejar).
- AppKey/NwkKey tidak bisa dibaca lewat SCP (selalu nol): preservasinya tidak terbukti dari jig.
- `ci/check_user_reset_scope.py` (sisi firmware).

## GD32-E22

Belum diuji.

## Catatan

Firmware ditutup 2026-12-07 di project/development @ de757ba (tag Appv1.45.0_BLv1.6.1). MR firmware !178, MR app !51. Implementasi app dilacak di kartu #233.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
