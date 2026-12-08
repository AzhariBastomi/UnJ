# Suite CL23 Image Check -- cek build dan versi App/Bootloader device terhadap paket rilis SWM (read-only).
# Simpan -> otomatis muncul di Add Test.

Feature: CL23 Image Check

  Scenario: CL23 Image Check
    Given get_build_info: Baca board rev dan jenis image (factory / release-debug)
    Then get_image_info: Baca versi, size, CRC App dan Bootloader - bandingkan dengan paket rilis
