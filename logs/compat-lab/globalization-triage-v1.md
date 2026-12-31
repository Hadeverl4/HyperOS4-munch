# HyperOS4 munch — internationalization and CN debloat dependency triage v1

**Review-only report. Zero removals and zero app replacements approved. Not a flashable ROM.**

## Verified scope

Original 745 donor/stock APK files; 648 via aapt1, 72 via aapt2, 23 via bounded Android binary AXML => **743 identified package manifests**.
Remaining two filenames in donor mi_ext are not ZIP APK archives. Stock munch vendor EROFS: 13 real APKs; ODM: zero.
Only 42 priority APK files had certificate verification attempted in the first pass. Package identity alone is not trust or install compatibility.

## Google availability in donor Android17 offline extracts

- com.android.vending: donor-product/priv-app/GooglePlayServicesUpdater/GooglePlayServicesUpdater.apk
- com.google.android.gms: **NO matching APK in scanned donor partitions**
- com.google.android.gsf: donor-system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk
- com.google.android.gsf.login: **NO matching APK in scanned donor partitions**

Critical: donor contains a com.android.vending APK under GooglePlayServicesUpdater and GSF in system_ext, but only com.google.android.gms.policy_sidecar_aps in GmsCore folder — not proven complete com.google.android.gms base. Stock Android14 has a GmsCore base; do not transplant it without Android17 compatibility analysis.
Validated Android17 GApps candidates outside firmware: official NikGapps and LineageOS MindTheGapps support API37 ARM64. No package downloaded, signature/installation test or firmware integration performed.

## Main UI Vietnamese resource configuration

| Folder | Real package | Source | vi resources metadata | Target SDK |
|---|---|---|---|---|
| MISettings | com.xiaomi.misettings | donor-product/priv-app/MISettings/MISettings.apk | yes | 36 |
| MIUIBrowser | com.android.browser | donor-product/priv-app/MIUIBrowser/MIUIBrowser.apk | yes | 35 |
| MIUIContactsT | com.android.contacts | donor-product/priv-app/MIUIContactsT/MIUIContactsT.apk | yes | 36 |
| MIUIFileExplorer | com.android.fileexplorer | donor-product/app/MIUIFileExplorer/MIUIFileExplorer.apk | yes | 36 |
| MIUISecurityCenter | com.miui.securitycenter | donor-product/priv-app/MIUISecurityCenter/MIUISecurityCenter.apk | no | 36 |
| MIUIThemeManager | com.android.thememanager | donor-product/app/MIUIThemeManager/MIUIThemeManager.apk | no | 35 |
| MiuiCamera | com.android.camera | donor-product/priv-app/MiuiCamera/MiuiCamera.apk | yes | 36 |
| MiuiHome | com.miui.home | donor-product/priv-app/MiuiHome/MiuiHome.apk | yes | 36 |
| MiuiSystemUI | com.android.systemui | donor-system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk | UNKNOWN: parser cannot inspect resources | 37 |
| Settings | com.android.settings | donor-system_ext/priv-app/Settings/Settings.apk | UNKNOWN: parser cannot inspect resources | 37 |

## App-level triage (dry-run only)

| Folder | Package | Class | Shared UID | Config references | Decision |
|---|---|---|---|---:|---|
| AnalyticsCore | com.miui.analytics | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 2 | **KEEP until validated** |
| BaiduIME | com.baidu.input_mi | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 4 | **KEEP until validated** |
| HyperGalleryPluginCn | com.hyper.gallery.plugin | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 1 | **KEEP until validated** |
| MINextpay | com.miui.nextpay | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 0 | **KEEP until validated** |
| MIUIBrowser | com.android.browser | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 7 | **KEEP until validated** |
| MIUIEmail | com.android.email | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 7 | **KEEP until validated** |
| MIUIFindDeviceCN | com.xiaomi.finddevice | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | android.uid.finddevice | 4 | **KEEP until validated** |
| MIUIHuanji | com.miui.huanji | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | android.uid.backup | 4 | **KEEP until validated** |
| MIUISuperMarket | com.xiaomi.market | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 9 | **KEEP until validated** |
| MIUIThemeStore | com.miui.themestore | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 2 | **KEEP until validated** |
| MIUIVirtualSim | com.miui.virtualsim | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 3 | **KEEP until validated** |
| MIUIXiaoAiSpeechEngine | com.xiaomi.mibrain.speech | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 3 | **KEEP until validated** |
| MIUIYellowPage | com.miui.yellowpage | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 5 | **KEEP until validated** |
| MSA | com.miui.systemAdSolution | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 1 | **KEEP until validated** |
| OS4VipAccount | com.xiaomi.vipaccount | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 5 | **KEEP until validated** |
| PaymentService | com.xiaomi.payment | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 0 | **KEEP until validated** |
| SmartHome | com.xiaomi.smarthome | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 7 | **KEEP until validated** |
| SogouIME | com.sohu.inputmethod.sogou.xiaomi | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 2 | **KEEP until validated** |
| VoiceAssistProxy | com.miui.voiceassistProxy | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 2 | **KEEP until validated** |
| XMSFKeeperCN | com.xiaomi.xmsfkeeper | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 0 | **KEEP until validated** |
| iFlytekIME | com.iflytek.inputmethod.miui | CHINA_MARKET_DEBLOAT_REVIEW_ONLY | — | 4 | **KEEP until validated** |
| GoogleServicesFramework | com.google.android.gsf | GOOGLE_PACKAGE_VALIDATE | com.google.uid.shared | 4 | **KEEP until validated** |
| GmsCore | com.google.android.gms.policy_sidecar_aps | KEEP_OR_VALIDATE | — | 0 | **KEEP until validated** |
| GooglePlayServicesUpdater | com.android.vending | KEEP_OR_VALIDATE | — | 10 | **KEEP until validated** |
| MISettings | com.xiaomi.misettings | KEEP_OR_VALIDATE | android.uid.system | 4 | **KEEP until validated** |
| MIUICloudBackup | com.miui.cloudbackup | KEEP_OR_VALIDATE | — | 2 | **KEEP until validated** |
| MIUICloudService | com.miui.cloudservice | KEEP_OR_VALIDATE | com.miui.cloudservice | 2 | **KEEP until validated** |
| MIUIContactsT | com.android.contacts | KEEP_OR_VALIDATE | — | 17 | **KEEP until validated** |
| MIUIFileExplorer | com.android.fileexplorer | KEEP_OR_VALIDATE | — | 4 | **KEEP until validated** |
| MIUISecurityAdd | com.miui.securityadd | KEEP_OR_VALIDATE | — | 3 | **KEEP until validated** |
| MIUIXiaomiAccount | com.xiaomi.account | KEEP_OR_VALIDATE | — | 1 | **KEEP until validated** |
| MiuiCamera | com.android.camera | KEEP_OR_VALIDATE | — | 26 | **KEEP until validated** |
| MIUISecurityCenter | com.miui.securitycenter | REPLACE_WITH_COMPATIBLE_INTERNATIONAL_BUILD | android.uid.system | 9 | **KEEP until validated** |
| MIUIThemeManager | com.android.thememanager | REPLACE_WITH_COMPATIBLE_INTERNATIONAL_BUILD | android.uid.theme | 4 | **KEEP until validated** |

## Protected stock vendor applications

- stock-vendor/app/CACertService/CACertService.apk (vendor.qti.hardware.cacert.server) — **KEEP hardware component**
- stock-vendor/app/CneApp/CneApp.apk (com.qualcomm.qti.cne) — **KEEP hardware component**
- stock-vendor/app/EidService/EidService.apk (com.rongcard.eid) — **KEEP hardware component**
- stock-vendor/app/GFTest/GFTest.apk (com.goodix.gftest) — **KEEP hardware component**
- stock-vendor/app/IFAAService/IFAAService.apk (org.ifaa.aidl.manager) — **KEEP hardware component**
- stock-vendor/app/IWlanService/IWlanService.apk (vendor.qti.iwlan) — **KEEP hardware component**
- stock-vendor/app/MipayService/MipayService.apk (org.mipay.android.manager) — **KEEP hardware component**
- stock-vendor/app/SensorTestTool/SensorTestTool.apk (com.fingerprints.sensortesttool) — **KEEP hardware component**
- stock-vendor/app/SoterService/SoterService.apk (com.tencent.soter.soterserver) — **KEEP hardware component**
- stock-vendor/app/TimeService/TimeService.apk (com.qualcomm.timeservice) — **KEEP hardware component**
- stock-vendor/app/com.qualcomm.qti.gpudrivers.kona.api30/com.qualcomm.qti.gpudrivers.kona.api30.apk (com.qualcomm.qti.gpudrivers.kona.api30) — **KEEP hardware component**
- stock-vendor/overlay/FrameworksResTarget.apk (android.overlay.target) — **KEEP hardware component**
- stock-vendor/overlay/WifiResTarget.apk (com.android.wifi.resources.overlay.target) — **KEEP hardware component**

## Next engineering actions

1. Verify exact Android17 GApps source/signatures and compare packages with existing Play Store/GSF to avoid duplicate signature conflicts.
2. Find and verify international SecurityCenter/ThemeManager same-package, API37-compatible builds; both donor originals have Xiaomi signer/shared UID, meaning naive third-party APK replacement is unsafe.
3. Collect Android17-compatible Vietnamese translation resources and validate exact strings and activity-level UI; Settings/SystemUI resource presence still UNKNOWN because older aapt cannot read their resource tables.
4. Perform DEX/ELF/IPC dependency checks before removing CN candidates. In a future separately staged v4, choose the smallest reversible set. Preserve v2/v3 product images.
5. No app deletion/locale build/flash is authorized by this data. Runtime and existing seven hard release blockers remain.
