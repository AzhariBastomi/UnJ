# Laporan QA REL-05 (#193): [P1][APP] REL-05 - FOTA Bootloader berakhir di bootloader, 102 NAK

| | |
|---|---|
| Kartu Trello | https://trello.com/c/aNd1gMK2 |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Setelah FOTA Bootloader unit harus kembali ke App; app tidak boleh melaporkan sukses bila unit masih di bootloader.

## Hasil yang terbukti

- Di Android (dilaporkan penguji, APK 1.14.0 release, App 2.1.0 / Boot 2.0.0): OK, KG200Z dan app sudah ditest.
- Riwayat 2026-11-27 (APK 1.11.2, App v1.44.1 / BL v1.6.1): FOTA Bootloader 64/64 frame, 102 ACK, tetapi unit tetap di bootloader (cmd 12 = 0xE5); app benar tidak mengklaim sukses. Pemulihan lewat FOTA App 263 frame berhasil.
- Jig: OTA App dengan cl23_ota2 terbukti kembali ke App (lihat OTA-01).

## UNVERIFIED (belum terbukti)

- FOTA Bootloader lewat jig (cl23_ota_bootloader): dilaporkan penguji sama dengan OTA App, tetapi tidak ada log; tidak dikejar atas keputusan penguji.
- Konfirmasi akar masalah firmware (validasi jump BL vs metadata page 59/62) pada BL v2.0.0 tidak tercatat di kartu.

## GD32-E22

Belum diuji.

## Catatan

MR app !38 sudah merge ke development (1.11.1). BlGetVersion dihapus; verifikasi BL ke App lewat cmd 12 dengan retry 102.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
