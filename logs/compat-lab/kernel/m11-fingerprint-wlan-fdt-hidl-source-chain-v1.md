# M11 fingerprint + WLAN source and vendor service chain (no physical runtime)

Authentic OEM DTBO munch entry16 and trial overlay parsed from immutable bytes; board ID50 unique source. Pinned munch .dtsi fingerprint FPC / Goodix both status ok and share TLMM reset GPIO24 and IRQ GPIO23. Exact FPC and Goodix compiled driver config=y and linked probes fpc1020_probe/gf_probe; **not proof both probe or either sensor physically exists**.

OEM entry16 fingerprint nodes: 2; families FPC, GOODIX. Trial fingerprint nodes: 2; families FPC, GOODIX.

| Image | FPC / Goodix matching FDT overlay node paths |
|---|---|
| OEM entry16 | FPC /fragment@118/__overlay__/fingerprint_fpc status=ok; GOODIX /fragment@118/__overlay__/fingerprint_goodix status=ok |
| PC-trial overlay | FPC /fragment@242/__overlay__/fingerprint_fpc status=ok; GOODIX /fragment@242/__overlay__/fingerprint_goodix status=ok |

Original vendor metadata fingerprint HIDL 2.1, FPC extension HIDL 3.0, Wi-Fi HIDL IWifi 1.4, fingerprint service late_start; FPC and Goodix post-fs insmod still source-only; generic trial WLAN config=y and linked HDD startup but no matching QCA6390/QCA6490 firmware or actual hardware selection proof. Vendor service binary presence in metadata-only partial extraction is not original full image proof.

No edits to init.rc, vendor HAL, firmware, DTBO, kernel, or device. Actual fingerprint HAL Android 17 compatibility, sensor probe and WLAN calibration/hardware remain NO GO.
