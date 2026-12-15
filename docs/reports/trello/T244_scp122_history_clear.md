# Laporan QA #244: [P1][FW] KG200Z: deactivation admission, SCP 122 history clear, silent-recovery report deferral

| | |
|---|---|
| Kartu Trello | https://trello.com/c/cazTpQRg |
| Status daftar | **Done** |
| Label | CL23-KG200Z |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Firmware App v2.0.1/v2.1.0: penolakan sesi untuk unit DEACTIVATED, re-arm Alarm B pada SCP 7, silent-recovery menyimpan alarm tanpa transmit, dan USR_HISTORY_CLEAR (SCP 122) yang hanya menghapus history page 0..23.

## Hasil yang terbukti

- Suite jig "CL23 KG200Z History Clear" (15 step): **PASS** (2026-12-15, percobaan kedua).
- Seed USAGE_WRITE 01/12/2026 = 1500 (ACK). Page 16 (slot ke-3 history; bulan 3/6/9/12) sebelum clear: `0c 00 00 00 dc 05 00 00 ...` (ada data).
- SCP 122: ACK ("Usage history dihapus, page 0..23").
- Sesudah clear: page 16, page 0 dan page 23 nol semua.
- Page 56, 57, 60, 63 identik byte demi byte sebelum dan sesudah clear (page 63 saat itu berisi JoinEUI non-default 01..08, jadi EUI tidak tersentuh).
- SCP 122 diulang: tetap ACK, tanpa efek tambahan.

## Sebagian / catatan

- Percobaan pertama memeriksa page 0, bukan page 16, sehingga clear belum terbukti. Suite diperbaiki (step `eeprom_dump_p16_nonzero` / `eeprom_dump_p16_zero`), hasil di atas dari percobaan kedua.

## UNVERIFIED (belum terbukti)

- Deactivation admission (unit non-aktif menolak sesi kecuali balasan port-4): butuh LNS, tidak bisa dari jig.
- Re-arm Alarm B pada SCP 7 off->on dan disable pada on->off: tidak ada log jig.
- Silent-recovery menyimpan alarm dan re-arm tanpa transmit: butuh catu daya variabel, tidak ada log jig.

## GD32-E22

Tidak diuji.

## Catatan

Kartu dipindah ke Done atas instruksi penguji (2026-12-15) karena kartu hanya berlabel CL23-KG200Z. Tiga item UNVERIFIED di atas tetap belum terbukti dan tidak ditutup oleh pemindahan kartu. #245 adalah duplikat kartu ini.

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
