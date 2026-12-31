# Original munch vendor/odm APK source audit

Original verified vendor_a.img, fsck.erofs --extract in ephemeral Docker; source mounted read-only, no images modified.

Vendor APKs: 13; original ODM APKs: 0.

| Source | Real package | SHA256 |
|---|---|---|
| stock-vendor/app/CACertService/CACertService.apk | vendor.qti.hardware.cacert.server | ab6a9017c1e88c8dec759452229090623525ac5b627154456bfe378f89f5cd5f |
| stock-vendor/app/CneApp/CneApp.apk | com.qualcomm.qti.cne | e25ee01843ea4ee7bec157bd6548ee55173ea703a956faa041d559eb0b8338ba |
| stock-vendor/app/EidService/EidService.apk | com.rongcard.eid | fad61d7c5c10496223dc220334771a5b948eed7a7c4d00756374e237d6067a42 |
| stock-vendor/app/GFTest/GFTest.apk | com.goodix.gftest | 7258165f425ddc089ef66cd5d8ef6010ef03b939459c9ea45541e474b6215e1b |
| stock-vendor/app/IFAAService/IFAAService.apk | org.ifaa.aidl.manager | 52a30d660c335b54bca6df7fadd2bd67f5db72c129d0dcd7764cea7c8dac9db5 |
| stock-vendor/app/IWlanService/IWlanService.apk | vendor.qti.iwlan | 38a096b579ae04e65e60f40f08df34c34758482c3f9d323bcdea39fae8759c5f |
| stock-vendor/app/MipayService/MipayService.apk | org.mipay.android.manager | 423163c5a6ac746772c708a8849c34bc1f3b2c6f2b2b20ddafd480b796acf7ed |
| stock-vendor/app/SensorTestTool/SensorTestTool.apk | com.fingerprints.sensortesttool | 23f7f84ad8d0112a4a6252c2074911708267f9d94075a5395315fc241ab5ea9e |
| stock-vendor/app/SoterService/SoterService.apk | com.tencent.soter.soterserver | e86be02824b3568148e0159d999a41f5e106e5dec1084e219674c521928d534a |
| stock-vendor/app/TimeService/TimeService.apk | com.qualcomm.timeservice | 264f198135600f20914f819503af370f9771134512ab67fb5f8241dd5569cf71 |
| stock-vendor/app/com.qualcomm.qti.gpudrivers.kona.api30/com.qualcomm.qti.gpudrivers.kona.api30.apk | com.qualcomm.qti.gpudrivers.kona.api30 | c72cb478d6cc5f8d722deec97e8f4944e4af4a1525b5b90aed30ab90389efec3 |
| stock-vendor/overlay/FrameworksResTarget.apk | android.overlay.target | 90fffc52ac986292fadf9e28d05419f03560dc3ba9689171662a1a2e6d1c8dab |
| stock-vendor/overlay/WifiResTarget.apk | com.android.wifi.resources.overlay.target | dd8ca5e654e752fa6788374316dd5928d7ff82e201ff8d05b66f61a18773f35f |

Vendor and ODM are stock Android14 munch, not the donor Android17 framework. Their APKs cannot be removed or substituted without a device-specific compatibility review.

No device, bootloader, system image, stock vendor image or underlying firmware modified.
