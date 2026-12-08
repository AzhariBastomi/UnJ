# Suite CL23 Post SWD Flash -- unit yang diflash lewat ST-Link: tulis metadata image (page 59) supaya bootloader mengenali App.
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 Post SWD Flash

  Scenario: CL23 Post SWD Flash
    Given write_image_meta: Tulis metadata App (size + CRC seluruh file + versi BL) ke EEPROM page 59
    Then get_image_info: Baca balik versi, size, CRC App dan Bootloader - validasi metadata
