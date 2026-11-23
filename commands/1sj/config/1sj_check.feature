# Suite cek jalur 1SJ: PC -> DALI Bridge -> pair PB6/PB7 -> bootloader.
# Unit harus sedang di bootloader (app tidak melayani SCP di pair ini).
# prefix: 1sj_check

Feature: 1SJ Check

  Scenario: 1SJ Check
    Given ping: Ping bootloader - cek seluruh rantai Bridge, kabel pair, dan bootloader
    And bl_get_info: Baca ABI/write base/security bootloader (BL_GET_INFO 106)
      | ABI | 1 |
      | Write base | 0x08008000 |
    And bl_get_commissioning: Baca record commissioning di EEPROM (BL_GET_COMMISSIONING 105, key tidak ditampilkan)
