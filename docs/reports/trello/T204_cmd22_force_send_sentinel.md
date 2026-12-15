# Laporan QA CMD-22 (#204): [P3][APP] CMD-22 - Force Send 0x0F + sentinel 0xFF GET_LORA_DATA (GAP-26/27)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/Q8Y8H6nJ |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

GAP-26: Force Send yang dibalas 0x0F tampil sebagai NG "sesi LoRaWAN". GAP-27: byte 54/55/56 = 0xFF tampil "tidak tersedia (MAC belum siap)", bukan 255.

## Hasil yang terbukti

- GAP-26 di Android (dilaporkan penguji, APK 1.14.0): Force Send pertama cmd=23 ACK "Uplink dikirim"; kedua (0,9 detik sesudahnya) rx cmd=23 NAK, step NG "Device sedang dalam sesi LoRaWAN - coba lagi setelah selesai"; percobaan ketiga sama. Tidak muncul "Status tidak dikenal".

## UNVERIFIED (belum terbukti)

- GAP-27: sentinel 0xFF tidak terpicu di bench (Diagnosa/Konfigurasi LoRa menampilkan nilai normal: DR 5, TxPwr 4). Suite jig "CL23 KG200Z LoRa Sentinel" (eksploratif) sudah dibuat tetapi belum dijalankan; hasil tanpa 0xFF tidak membuktikan apa-apa.
- Tampilan layar pesan NG tidak dilihat (hanya log).
- Unit test `LoraSentinelStatusTest` belum dijalankan di sesi ini.

## GD32-E22

Belum diuji.

## Catatan

Pemicu 0xFF dari sisi jig tidak diketahui (firmware menulis 0xFF hanya bila pembacaan parameter MAC gagal). MR app !38.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
