# HyperOS 4 munch — APK manifest and internationalization inventory (offline)

**Read-only source audit: no APK executed, no APK removed, no image rebuilt or flashed.**

## Coverage

| Partition source | APK files | Parsed packages | Has vi resource config |
|---|---:|---:|---:|
| donor-system | 69 | 23 | 1 |
| donor-system_ext | 65 | 36 | 3 |
| donor-product | 252 | 234 | 90 |
| donor-mi_ext | 7 | 5 | 2 |
| stock-system | 65 | 64 | 1 |
| stock-system_ext | 61 | 60 | 4 |
| stock-product | 226 | 226 | 108 |

**Total:** 745 APK files, 648 parsed, 97 failures, 42 priority candidates.

**Important:** vi locale configuration only signals potential string resources; it is not proof of complete Vietnamese UI or working Android 17 service integration.

## Google components in inventoried partitions

| Package | Purpose | Donor APK matches | Stock matches |
|---|---|---|---|
| com.android.vending | Google Play Store | donor-product/priv-app/GooglePlayServicesUpdater/GooglePlayServicesUpdater.apk | stock-product/priv-app/GooglePlayServicesUpdater/GooglePlayServicesUpdater.apk |
| com.google.android.gsf | Google Services Framework | **not found within scoped partitions** | stock-system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk |
| com.google.android.gms | Google Play services | **not found within scoped partitions** | stock-product/priv-app/GmsCore/GmsCore.apk |
| com.google.android.gsf.login | Google Account Manager (legacy name) | **not found within scoped partitions** | not found |
| com.google.android.googlequicksearchbox | Google Search | **not found within scoped partitions** | not found |

## Risk-ranked preliminary candidates (donor)

These are candidates for further investigation, **not a removal manifest**.

| Folder | APK package | Partition | vi config | sharedUserId | Manifest XML exact package references | Triage |
|---|---|---|---|---|---:|---|
| AIService | com.xiaomi.aiservice | donor-product | yes | — | 2 | KEEP REVIEW - text reference |
| AnalyticsCore | com.miui.analytics | donor-product | no/unknown | — | 2 | KEEP REVIEW - text reference |
| BaiduIME | com.baidu.input_mi | donor-product | no/unknown | — | 4 | KEEP REVIEW - text reference |
| ConfigUpdater | com.google.android.configupdater | donor-product | yes | — | 3 | KEEP REVIEW - text reference |
| GmsCore | com.google.android.gms.policy_sidecar_aps | donor-product | yes | — | 0 | KEEP REVIEW - system app |
| GoogleExtShared | UNKNOWN | donor-product | no/unknown | — | 0 | UNKNOWN - metadata/signature |
| GoogleLocationHistory | com.google.android.gms.location.history | donor-product | yes | — | 0 | KEEP REVIEW - system app |
| GooglePlayServicesUpdater | com.android.vending | donor-product | no/unknown | — | 10 | KEEP REVIEW - text reference |
| HyperGalleryPluginCn | com.hyper.gallery.plugin | donor-product | no/unknown | — | 1 | KEEP REVIEW - text reference |
| MINextpay | com.miui.nextpay | donor-product | yes | — | 0 | KEEP REVIEW - system app |
| MISettings | com.xiaomi.misettings | donor-product | yes | android.uid.system | 4 | KEEP REVIEW - shared UID |
| MIUIAICR | com.xiaomi.aicr | donor-product | yes | — | 2 | KEEP REVIEW - text reference |
| MIUIAiasstService | com.xiaomi.aiasst.service | donor-product | yes | android.uid.system | 2 | KEEP REVIEW - shared UID |
| MIUIBrowser | com.android.browser | donor-product | yes | — | 7 | KEEP REVIEW - text reference |
| MIUICloudBackup | com.miui.cloudbackup | donor-product | no/unknown | — | 2 | KEEP REVIEW - text reference |
| MIUICloudService | com.miui.cloudservice | donor-product | yes | com.miui.cloudservice | 2 | KEEP REVIEW - shared UID |
| MIUIContactsT | com.android.contacts | donor-product | yes | — | 17 | KEEP REVIEW - text reference |
| MIUIEmail | com.android.email | donor-product | yes | — | 7 | KEEP REVIEW - text reference |
| MIUIFileExplorer | com.android.fileexplorer | donor-product | yes | — | 4 | KEEP REVIEW - text reference |
| MIUIFindDeviceCN | com.xiaomi.finddevice | donor-product | no/unknown | android.uid.finddevice | 4 | KEEP REVIEW - shared UID |
| MIUIHuanji | com.miui.huanji | donor-product | no/unknown | android.uid.backup | 4 | KEEP REVIEW - shared UID |
| MIUIScreenshot | com.miui.screenshot | donor-product | yes | — | 1 | KEEP REVIEW - text reference |
| MIUISecurityAdd | com.miui.securityadd | donor-product | yes | — | 3 | KEEP REVIEW - text reference |
| MIUISecurityCenter | com.miui.securitycenter | donor-product | no/unknown | android.uid.system | 9 | KEEP REVIEW - shared UID |
| MIUISuperMarket | com.xiaomi.market | donor-product | yes | — | 9 | KEEP REVIEW - text reference |
| MIUIThemeManager | com.android.thememanager | donor-product | no/unknown | android.uid.theme | 4 | KEEP REVIEW - shared UID |
| MIUIThemeStore | com.miui.themestore | donor-product | no/unknown | — | 2 | KEEP REVIEW - text reference |
| MIUIVirtualSim | com.miui.virtualsim | donor-product | yes | — | 3 | KEEP REVIEW - text reference |
| MIUIXiaoAiSpeechEngine | com.xiaomi.mibrain.speech | donor-product | yes | — | 3 | KEEP REVIEW - text reference |
| MIUIXiaomiAccount | com.xiaomi.account | donor-product | yes | — | 1 | KEEP REVIEW - text reference |
| MIUIYellowPage | com.miui.yellowpage | donor-product | yes | — | 5 | KEEP REVIEW - text reference |
| MSA | com.miui.systemAdSolution | donor-product | no/unknown | — | 1 | KEEP REVIEW - text reference |
| MiuiCamera | com.android.camera | donor-product | yes | — | 26 | KEEP REVIEW - text reference |
| MiuiHome | com.miui.home | donor-product | yes | — | 14 | KEEP REVIEW - text reference |
| OS4VipAccount | com.xiaomi.vipaccount | donor-product | no/unknown | — | 5 | KEEP REVIEW - text reference |
| PaymentService | com.xiaomi.payment | donor-product | no/unknown | — | 0 | KEEP REVIEW - system app |
| SmartHome | com.xiaomi.smarthome | donor-product | yes | — | 7 | KEEP REVIEW - text reference |
| SogouIME | com.sohu.inputmethod.sogou.xiaomi | donor-product | no/unknown | — | 2 | KEEP REVIEW - text reference |
| VoiceAssistProxy | com.miui.voiceassistProxy | donor-product | yes | — | 2 | KEEP REVIEW - text reference |
| XMSFKeeperCN | com.xiaomi.xmsfkeeper | donor-product | no/unknown | — | 0 | KEEP REVIEW - system app |
| iFlytekIME | com.iflytek.inputmethod.miui | donor-product | no/unknown | — | 4 | KEEP REVIEW - text reference |
| wps-lite | cn.wps.moffice_eng.xiaomi.lite | donor-product | no/unknown | — | 3 | KEEP REVIEW - text reference |

## Safety limitations

- aapt badging yields package, SDK, permission and language configuration metadata, not proof of complete translation.
- aapt xmltree was analyzed for priority APKs only; apksigner certificate verification was limited to priority APKs.
- Manifest declaration and static XML references are insufficient to prove removal safety; DEX/native code, system server, implicit intents, services, binders and update paths may depend on the package.
- This scope covers donor and stock system/system_ext/product plus donor mi_ext extracted sources, **not** stock vendor/odm or updated APEX, nor runtime /data. An absent package is absent only in the scanned scope.
- Signer SHA256 identifies a key/certificate; Xiaomi key match does not make a lower-API global APK compatible with donor HyperOS 4.
- Source product volume is from original verified donor image; rebuilt product v3 was not changed or independently unpacked by this inventory.
- No installer, boot image, super image or flash permission has been created.

## Next

1. Inspect any APKs in original stock vendor/odm, and confirm Google Services Framework/Play Store availability from trustworthy legally redistributable international sources.
2. Resolve replacements for SecurityCenter and ThemeManager with matching package, SDK, privileged permissions and signing chain.
3. Build deeper dependency evidence (XML/DEX/ELF), curate locale and replacements, keep UNKNOWN packages installed.
4. Only then produce a reversible non-flashable test image v4. Physical test requires separate approval and backup/restore plan.
