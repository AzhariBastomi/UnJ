# Integrasi 1SJ LCU di UnJ — 23 November 2026

Sumber: repo `1sj-lcu` (`CONTEXT.md`, `Docs/DALI_COMMUNICATION.md`, `CommissioningCommands/`).
Versi app UnJ: **2.1.0 → 2.2.0** (MINOR: device baru).

## 1. Jalur komunikasi

```
PC (koneksi "uart", 115200) → DALI Bridge (USART3) → 9600 inverted → pair PB6/PB7 → bootloader DALI_Test
```

- SCP hanya dilayani **bootloader**. App memakai pair yang sama untuk DALI asli (bit-bang 1200 baud), jadi
  unit harus sedang di bootloader (EEPROM blank / boot reason 2, atau masuk lewat downlink app `0x1E`).
- Koneksi `uart` di `config/config.json` = port **host** Bridge, bukan LCU. Adapter = USB-TTL FTDI "USB Serial" (FT232R), dipakai bersama koneksi `uart`
  (115200, parser cl23 crc32mpeg2): tidak ada koneksi terpisah, port dicari lewat `device_name`.
- Frame = SCP/CL23: `FF FF | 01 0F 00 | LEN | 02 | CMD | DATA | 03 | CRC32-MPEG2 (LE) | 04`.
  Frame ping hasilnya identik dengan blob `dali_test[]` di firmware (`01 0f 00 0c 02 00 03 27 43 26 dd 04`).

## 2. Beda dengan CL23 (kenapa `commands/1sj/base.py` punya `xfer` sendiri)

| Hal | CL23 | 1SJ bootloader |
|---|---|---|
| Frame > 255 B | `LEN=0xFF` + `EXT_LEN` 2 byte setelah CMD | `LEN=0xFF` saja; firmware hitung panjang dari field `len` payload (`BL_FW_DATA` = payload + 16) |
| Frame ditolak | NAK | 1 byte mentah `0xE0`–`0xE6` (SOT/LEN/EOT/CRC/CMD/MODE) → didiagnosa dari byte mentah |
| Baud ke port | 9600 IrDA (CH340) | 115200 ke Bridge |

## 3. Command / step (`commands/1sj/`, `_steps.json`)

| Step | CMD | File | Catatan |
|---|---|---|---|
| `ping` | 0 | `ping.py` | cek rantai Bridge → pair → bootloader |
| `bl_get_info` | 106 | `bl_get_info.py` | NG bila `abi != 1` atau write base ≠ `0x08008000` |
| `bl_get_commissioning` | 105 | `bl_get_commissioning.py` | baca saja; key tidak ditampilkan (hanya terisi/kosong) |
| `write_fw` | 100 + 101 | `bl_write_firmware.py` | header 0x200 + body, 512 B/frame, progress bar |
| `bl_goto_app` | 102 | `bl_goto_app.py` | verifikasi image lalu lompat; NAK = unit tetap di bootloader |

Suite (`commands/1sj/config/*.feature`, otomatis muncul di Add Test): `1sj_check` (ping, info, commissioning) dan
`1sj_ota` (+ `1sj_ota.json` untuk pilih file lewat tombol **1SJ OTA Settings**).
Flash ST-Link: `commands/flash/config/1sj.json` + `.feature` (`flash:1sj:*`; region combined / boot / app; file
diisi lewat Flash Settings, sengaja kosong).

## 4. Penyimpangan dari script host 1sj-lcu (`LcuOtaUpdate.py`) — sengaja

- `BL_SET_RDY` dikirim **12 B** (size 4 + crc 4 + version **4**); script host memakai `raw[0:3]` (3 B) → payload 11 B,
  sedangkan `scp_prepare_bootloader` menolak selain 12 B. Perlu dicek di hardware.
- Frame `BL_FW_DATA` yang gagal **diulang**; script host `continue` ke frame berikutnya sehingga frame itu terlewat.
- Aktivasi (`BL_GOTO_APP`) step terpisah, seperti flow OTA CL23.

## 5. Belum dibuat / perlu keputusan

- **FTM `0x65` (DALI comm test)**: stub di firmware (selalu NAK) dan host (payload tidak pernah didefinisikan) — tidak dibuat.
- **`USR_REBOOT_BOOTLOADER` (5)**: di bootloader hanya ACK (no-op), bukan reboot — tidak dibuat. Masuk bootloader dari app
  lewat downlink LoRaWAN `0x1E`, di luar jalur SCP.
- **`BL_SET/GET_COMMISSIONING` set (104)**: tidak dibuat; butuh kredensial per-device (jangan di-hardcode, LCU-032).
- **Flash firmware Bridge (STM32G431)** tidak ada di Makefile 1sj-lcu maupun suite flash ini.
- **Belum dicoba ke hardware**: yang diuji hanya self-check `__main__` dan simulasi serial palsu (frame, CRC, ACK/NAK, E4,
  timeout, ulang frame). Jalankan suite `1sj_check` di jig sebelum `1sj_ota`.
- Koneksi `uart` ikut siklus auto-connect semua koneksi (retry 5 detik) — log menampilkan NG selama Bridge belum dicolok.
