# Laporan QA LIFE-21 (#201): [P2][APP] LIFE-21 - Factory reset 109 + EEPROM page read 110 (GAP-20)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/6jBeph8M |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Aksi admin factory reset (SCP 109, payload "FACT") dengan konfirmasi ganda dan peringatan konsekuensi, plus decode EEPROM page read (SCP 110).

## Hasil yang terbukti

- Payload 109 "FACT" (`46 41 43 54`) dijawab 5 B `11 00 00 00 00`; unit kembali sebagai App (tidak macet di bootloader).
- SCP 110: 16 B per page, sweep 0..63 terbaca. Pasca-reset: page 0..23 = 00, page 62 = `ff ff 00 00 5a 00`, page 58 (SN) dan DevEUI di page 63 tetap terisi.
- Suite "CL23 KG200Z FR-01 EUI" **PASS**: JoinEUI di-set 01..08 sebelum 109; sesudah 109 page 63 = DevEUI (tetap) | JoinEUI nol (default).
- Koreksi daftar konsekuensi: 109 mempertahankan DevEUI dan serial number, mengembalikan key dan JoinEUI ke default, menghapus history. Teks "EUI terhapus" tanpa pembeda tidak akurat.
- SCP 110 dipakai memverifikasi wipe per halaman pada suite History Clear (page 16/0/23 nol).

## Sebagian / catatan

- Di Android (dilaporkan penguji, APK 1.14.0): factory reset tidak menghapus NwkKey dan unit tidak macet di bootloader.

## UNVERIFIED (belum terbukti)

- Layar admin di app Android: konfirmasi ganda dan teks peringatan dicocokkan manual dengan daftar konsekuensi di atas (belum dicek).
- Keputusan: aksi 109 tetap di app (LIFE-21) atau dihapus (#246) masih menunggu jawaban tim.

## GD32-E22

Belum diuji.

## Catatan

MR app !34 (`fix/p2-life-21-factory`).

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
