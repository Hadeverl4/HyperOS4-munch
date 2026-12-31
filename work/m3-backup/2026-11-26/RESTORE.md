# Milestone 3 / P0 backup — 2026-11-26 (device state = M2.7b on KiProject base)

Read from the phone in TWRP (slot a active), streamed with `adb exec-out dd`, SHA256 compared phone vs PC
(`SHA256SUMS.device`, `SHA256SUMS.pc`). Do NOT upload or share: `persist`, `modemst1`, `modemst2`, `fsg`, `fsc`
contain device identifiers / modem calibration.

State captured:
- super (system v2, system_ext v6, product v18, mi_ext v4, vendor/odm KiProject) — full 9,126,805,504 bytes
- boot, dtbo, vendor_boot, vbmeta, vbmeta_system: both slots (KiProject boot chain)
- modem a/b, persist, modemst1/modemst2/fsg/fsc

Restore (only with the owner's explicit go-ahead, phone in TWRP, after re-checking each file's SHA256 against SHA256SUMS.pc):
1. Small partitions: `adb push <p>.img /tmp/ && adb shell dd if=/tmp/<p>.img of=/dev/block/by-name/<p> bs=1048576` then
   `adb shell sha256sum /dev/block/by-name/<p>` must equal the listed value. (If a raw write is refused while TWRP holds the
   block device, use a TWRP zip like work/compat-lab/candidate-flash-v2/twrp-zips/*.zip.)
2. super: `fastboot flash super super.img` from the bootloader (not fastbootd) restores all logical partitions at once.
3. EFS (modemst1/modemst2/fsg/fsc) and persist: restore ONLY if IMEI/baseband/sensors are lost; same dd method.
4. Never relock the bootloader.
