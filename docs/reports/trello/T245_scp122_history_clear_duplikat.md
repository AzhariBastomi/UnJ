# Laporan QA #245: [P1][FW] KG200Z: deactivation admission, SCP 122 history clear, silent-recovery report deferral (duplikat #244)

| | |
|---|---|
| Kartu Trello | https://trello.com/c/2Tidztlh |
| Status daftar | **Done** |
| Label | CL23-KG200Z |
| Tanggal laporan | 2026-12-15 |
| Lingkungan jig | JIG UnJ untuk KG200Z (COM21), firmware App 2.1.0 / Boot 2.0.0, unit SN SM-2026090000003 |
| Penguji | Azhari Bastomi |

## Tujuan kartu

Sama dengan #244 (kartu duplikat; MR firmware !187, MR app terkait !56).

## Hasil yang terbukti

- Hasil identik dengan #244: suite "CL23 KG200Z History Clear" **PASS** (2026-12-15).
- Page 16 berisi data sebelum clear (seed 1500 di 01/12/2026), SCP 122 ACK, page 0/16/23 jadi nol, page 56/57/60/63 identik sebelum dan sesudah, SCP 122 kedua tetap ACK.
- Rincian lengkap ada di laporan #244 (`T244_scp122_history_clear.md`).

## UNVERIFIED (belum terbukti)

- Deactivation admission, re-arm Alarm B (SCP 7) dan silent-recovery report deferral: tidak bisa dari jig, belum ada bukti.

## GD32-E22

Tidak diuji.

## Catatan

Dipindah ke Done bersama #244 atas instruksi penguji (2026-12-15).

## Sumber

Komentar pada kartu Trello dan log jig yang dikirim penguji (2026-12-15). Bagian yang bertanda "dilaporkan penguji" tidak disertai log jig.
