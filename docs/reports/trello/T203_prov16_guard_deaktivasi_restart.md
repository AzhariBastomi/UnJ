# Laporan QA PROV-16 (#203): [P2][APP] PROV-16 - Guard Deaktivasi+Restart pakai status device (GAP-15)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/GLQy7Bpp |
| Status daftar | **Testing** |
| Label | CL23 GD32-E22, CL23-KG200Z, android-app |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Tawaran Deaktivasi+Restart hanya muncul bila device memang aktif/sesi hidup; NAK karena device nonaktif tidak boleh menawarkan restart.

## Hasil yang terbukti

- Suite jig "CL23 KG200Z Provisioning Guard": **PASS** (2026-12-15).
- Unit nonaktif (Activation = Deactivated): tulis provisioning SET_DEV_CLASS (cmd 0x15) dijawab ACK (0x11).
- Setelah unit diaktifkan (USR_SET_CFG ACK, Activation = Activated): tulis yang sama dijawab NAK (0x0F). NAK sudah muncul saat dev_info masih "Joined: No".
- Unit kembali nonaktif setelah USR_RESET_CFG.
- Di Android (dilaporkan penguji, APK 1.14.0): Deaktivasi (8,9,122,8) dan Aktivasi 9 step Passed; wizard 18 step pada device nonaktif semua ACK, tanpa tawaran Deaktivasi+Restart.

## Sebagian / catatan

- Cakupan jig: hanya satu perintah provisioning (cmd 0x15), bukan 16, 20, 37, 112.

## UNVERIFIED (belum terbukti)

- Kasus NAK saat device aktif di app (tawaran restart muncul) belum teramati di Android; hanya tercakup unit test `provisioningSessionActive` / `isProvisioningNak`.
- Logika tawaran restart di app tidak bisa dari jig.

## GD32-E22

Belum diuji.

## Catatan

Catatan penguji: RTC device 16-18 detik lebih cepat dari HP; pesan step 17 bertentangan dengan step 9 (kemungkinan snapshot lama). MR app !32.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
