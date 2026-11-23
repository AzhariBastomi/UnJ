# Suite OTA 1SJ lewat bootloader (SCP lewat DALI Bridge). Unit harus di bootloader.
# Firmware (L4MPUv*.bin berheader 0x200) dipilih lewat tombol "1SJ OTA Settings" -> 1sj_ota.json.
# prefix: 1sj_ota

Feature: 1SJ OTA

  Scenario: 1SJ OTA
    Given ping: Pastikan unit di bootloader dan jalur DALI pair hidup
    And bl_get_info: Cek write base & kemampuan verifikasi tanda tangan bootloader
    And write_fw: BL_SET_RDY (hapus region app) lalu kirim header + body 512 B per frame
    And bl_goto_app: Bootloader verifikasi image lalu lompat ke app (BL_GOTO_APP 102)
