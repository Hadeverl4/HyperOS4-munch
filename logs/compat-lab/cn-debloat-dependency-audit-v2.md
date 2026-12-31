# HyperOS4 munch — CN debloat dependencies, source-level v2

**NO APK approved for deletion or replacement. This is a read-only metadata analysis, not runtime proof.**

Input provenance: existing source APK inventory and 21-item fail-closed triage; SHA256 of each input recorded in JSON report.

## Summary

- Donor APKs already inventoried: 393
- CN-market review candidates: 21
- Known international IME package names in donor: none of the three known Latin/Google IME IDs; completeness not proven
- Review tier counts: P0_HOLD_PRIVILEGE_OR_SHARED_UID=4, P1_HOLD_DEPENDENCY_OR_REPLACEMENT=8, P2_REVIEW_STATIC_GAP=9
- Approved removals: **0**.

| Candidate folder | Real package | Privileged/shared UID | Donor config refs | Manifest services+providers+receivers | Tier |
|---|---|---|---:|---:|---|
| MIUIBrowser | com.android.browser | priv-app | 4 | 85 | P0_HOLD_PRIVILEGE_OR_SHARED_UID |
| MIUIFindDeviceCN | com.xiaomi.finddevice | priv-app; sharedUID | 2 | 92 | P0_HOLD_PRIVILEGE_OR_SHARED_UID |
| MIUIHuanji | com.miui.huanji | ; sharedUID | 3 | 25 | P0_HOLD_PRIVILEGE_OR_SHARED_UID |
| MIUIYellowPage | com.miui.yellowpage | priv-app | 3 | 8 | P0_HOLD_PRIVILEGE_OR_SHARED_UID |
| BaiduIME | com.baidu.input_mi | — | 2 | 56 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| MIUIEmail | com.android.email | — | 4 | 55 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| MIUISuperMarket | com.xiaomi.market | — | 4 | 123 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| MIUIThemeStore | com.miui.themestore | — | 2 | 2 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| MIUIVirtualSim | com.miui.virtualsim | — | 1 | 41 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| SmartHome | com.xiaomi.smarthome | — | 4 | 171 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| SogouIME | com.sohu.inputmethod.sogou.xiaomi | — | 1 | 44 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| iFlytekIME | com.iflytek.inputmethod.miui | — | 3 | 33 | P1_HOLD_DEPENDENCY_OR_REPLACEMENT |
| AnalyticsCore | com.miui.analytics | — | 1 | 12 | P2_REVIEW_STATIC_GAP |
| HyperGalleryPluginCn | com.hyper.gallery.plugin | — | 1 | 7 | P2_REVIEW_STATIC_GAP |
| MINextpay | com.miui.nextpay | — | 0 | 23 | P2_REVIEW_STATIC_GAP |
| MIUIXiaoAiSpeechEngine | com.xiaomi.mibrain.speech | — | 2 | 2 | P2_REVIEW_STATIC_GAP |
| MSA | com.miui.systemAdSolution | — | 0 | 28 | P2_REVIEW_STATIC_GAP |
| OS4VipAccount | com.xiaomi.vipaccount | — | 3 | 30 | P2_REVIEW_STATIC_GAP |
| PaymentService | com.xiaomi.payment | — | 0 | 20 | P2_REVIEW_STATIC_GAP |
| VoiceAssistProxy | com.miui.voiceassistProxy | — | 2 | 2 | P2_REVIEW_STATIC_GAP |
| XMSFKeeperCN | com.xiaomi.xmsfkeeper | — | 0 | 1 | P2_REVIEW_STATIC_GAP |

## Source-level text references requiring review

### MIUIBrowser — com.android.browser
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/touch_unresponsiveness_detection_list.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/permissions/privapp-permissions-product.xml (POLICY_CONFIG_REFERENCE)
### MIUIFindDeviceCN — com.xiaomi.finddevice
- donor-system_ext/etc/permissions/privapp-permissions-miui-system-ext.xml (POLICY_CONFIG_REFERENCE)
- donor-product/etc/permissions/privapp-permissions-product.xml (POLICY_CONFIG_REFERENCE)
### MIUIHuanji — com.miui.huanji
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/permissions/package-shareduid-allowlist-miui-system-ext.xml (POLICY_CONFIG_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### MIUIYellowPage — com.miui.yellowpage
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/permissions/privapp-permissions-product.xml (POLICY_CONFIG_REFERENCE)
- donor-product/etc/device_features/pudding.xml (OTHER_TEXT_REFERENCE)
### BaiduIME — com.baidu.input_mi
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### MIUIEmail — com.android.email
- donor-system/etc/sysconfig/qti_whitelist.xml (POLICY_CONFIG_REFERENCE)
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/device_features/pudding.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### MIUISuperMarket — com.xiaomi.market
- donor-system_ext/etc/forcedarkconfig/com.xiaomi.market.json (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/sysconfig/xiaomi_app_link_whitelist.xml (POLICY_CONFIG_REFERENCE)
- donor-system_ext/etc/touch_unresponsiveness_detection_list.xml (OTHER_TEXT_REFERENCE)
### MIUIThemeStore — com.miui.themestore
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### MIUIVirtualSim — com.miui.virtualsim
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### SmartHome — com.xiaomi.smarthome
- donor-system_ext/etc/cloud_control/cloud_control_preset.json (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/perf_pkgconfig.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/touch_unresponsiveness_detection_list.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### SogouIME — com.sohu.inputmethod.sogou.xiaomi
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
### iFlytekIME — com.iflytek.inputmethod.miui
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/cloud_control/cloud_control_preset.json (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### AnalyticsCore — com.miui.analytics
- donor-product/etc/mspc.default.json (OTHER_TEXT_REFERENCE)
### HyperGalleryPluginCn — com.hyper.gallery.plugin
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### MIUIXiaoAiSpeechEngine — com.xiaomi.mibrain.speech
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### OS4VipAccount — com.xiaomi.vipaccount
- donor-system_ext/etc/audio_app_registry.xml (OTHER_TEXT_REFERENCE)
- donor-system_ext/etc/forcedarkconfig/com.xiaomi.vipaccount.json (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)
### VoiceAssistProxy — com.miui.voiceassistProxy
- donor-system_ext/etc/cloud_control/cloud_control_preset.json (OTHER_TEXT_REFERENCE)
- donor-product/etc/removable_apk_info.xml (OTHER_TEXT_REFERENCE)

## Triage consequences

- P0: shared UID/priv-app — retain; check linked UID packages, signatures, privileged permission grants, providers/services, app ops and security dependencies.
- P1: explicit donor configuration, IME replacement prerequisite, or user-facing integration — retain until an Android17-compatible alternative and DEX/IPC evidence exist.
- P2: no obvious privileged/config dependency in this evidence — still KEEP; requires DEX/native linkage, dynamic intents and boot/runtime testing before any delete.
- All three donor Chinese keyboards remain in place; no safe removal without an installed, defaultable Vietnamese-capable keyboard plus secure input compatibility.
- App-free text search is not a dependency proof: stock refs are shown separately and do not prove the Android17 donor uses them.
- Later compare findings against matched HyperOS3 China/Xiaomi.eu source pair; never blindly port Android16 APKs to Android17.

## Limits
- Only original APK inventories and textual package references, not new raw APK scanning
- No DEX call graph, runtime IPC, linker/native library dependency or AVC denials
- Compiled binary XML may not be represented; exported components not proven
- No textual references never means deletion is safe
- Vendor/odm hardware services and all shared UID app groups retained

Next: inspect Android17 donor package/DEX integration and necessary replacement IME/Google packages; do not modify ROM images.
