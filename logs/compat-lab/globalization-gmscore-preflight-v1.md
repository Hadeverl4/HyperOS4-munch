# GmsCore Android17 selective integration preflight — read-only

Verified official NikGapps zip SHA256, nested Core component ZIP CRC and six original source APK signatures in prior audit. NO installer executed.
Select only the com.google.android.gms base APK, not automatic Store/GSF or all Pixel/Nexus sysconfig artifacts.

## Package identity

- Source com.google.android.gms SDK 36, signing cert 5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402, APK SHA256 ec44fa4d8f0a304f66f10b281568fa583acf9334bf14557b999740e2290e31d9.
- Existing donor Play Store and GSF packages are separate and retained; donor GmsCore independent sidecar is not the main package.

## Files embedded in the NikGapps GmsCore module

| Entry | Target product path | Bytes | Exists in original donor? | Parent exists? | XML package owners |
|---|---|---:|---|---|---|
| ___overlay/GmsCoreOverlay.apk | overlay/GmsCoreOverlay.apk | 20818 | False | True |  |
| ___etc___default-permissions/default-permissions-nikgapps.xml | etc/default-permissions/default-permissions-nikgapps.xml | 15286 | False | True | com.google.android.GoogleCamera, com.google.android.adservices, com.google.android.apps.accessibility.voiceaccess, com.google.android.apps.actionsservice, com.google.android.apps.assistant, com.google.android.apps.camera.services, com.google.android.apps.cbrsnetworkmonitor, com.google.android.apps.diagnosticstool, com.google.android.apps.internal.betterbug, com.google.android.apps.mediashell, com.google.android.apps.pixel.agent, com.google.android.apps.pixel.creativeassistant |
| ___etc___permissions/NikGapps-privapp-permissions-google-p.xml | etc/permissions/NikGapps-privapp-permissions-google-p.xml | 63581 | False | True | com.android.angle, com.android.hotwordenrollment.okgoogle, com.android.hotwordenrollment.xgoogle, com.android.systemui.clocks, com.android.vending, com.breel.wallpapers19, com.google.ambient.streaming, com.google.android.GoogleCamera, com.google.android.aicore, com.google.android.apps.aiwallpapers, com.google.android.apps.betterbug, com.google.android.apps.betterbug.partners |
| ___etc___permissions/NikGapps-privapp-permissions-google-se.xml | etc/permissions/NikGapps-privapp-permissions-google-se.xml | 16362 | False | True | com.android.emergency, com.android.hbmsvmanager, com.android.multiuser, com.android.pixeldisplayservice, com.android.refreshratecontrol, com.android.settings, com.android.systemui, com.android.yadayada, com.google.android.apps.magicportrait, com.google.android.apps.nest.castauth, com.google.android.apps.nexuslauncher, com.google.android.apps.overlay.companion |
| ___etc___permissions/NikGapps-privapp-permissions-google.xml | etc/permissions/NikGapps-privapp-permissions-google.xml | 16515 | False | True | com.android.hotwordenrollment.okgoogle, com.android.hotwordenrollment.xgoogle, com.google.SSRestartDetector, com.google.android.apps.diagnosticstool, com.google.android.apps.dreamliner, com.google.android.apps.pixel.agent, com.google.android.apps.pixel.dcservice, com.google.android.apps.pixel.psi, com.google.android.apps.pixel.subzero, com.google.android.apps.setupwizard.searchselector, com.google.android.apps.stargate, com.google.android.apps.wellbeing |
| ___etc___permissions/NikGapps-split-permissions-google.xml | etc/permissions/NikGapps-split-permissions-google.xml | 919 | False | True |  |
| ___etc___security___fsverity/gms_fsverity_cert.der | etc/security/fsverity/gms_fsverity_cert.der | 1484 | True | True |  |
| ___etc___security___fsverity/play_store_fsi_cert.der | etc/security/fsverity/play_store_fsi_cert.der | 1422 | True | True |  |
| ___etc___sysconfig/GoogleCamera_6gb_or_more_ram.xml | etc/sysconfig/GoogleCamera_6gb_or_more_ram.xml | 343 | False | True | com.google.android.GoogleCamera |
| ___etc___sysconfig/NikGapps-google-hiddenapi-package-whitelist.xml | etc/sysconfig/NikGapps-google-hiddenapi-package-whitelist.xml | 7101 | False | True | android.car.cluster.maserati, com.android.apps.tag, com.android.auto.embedded.cts.verifier, com.android.car.bugreport, com.android.car.carlauncher, com.android.car.home, com.android.car.retaildemo, com.android.car.settingslib.robotests, com.android.car.setupwizardlib.robotests, com.android.cardock, com.android.connectivity.metrics, com.android.facelock |
| ___etc___sysconfig/NikGapps-google-install-constraints-package-allowlist.xml | etc/sysconfig/NikGapps-google-install-constraints-package-allowlist.xml | 3201 | False | True | com.android.apex.cts.shim, com.google.android.adbd, com.google.android.adservices, com.google.android.appsearch, com.google.android.art, com.google.android.captiveportallogin, com.google.android.cellbroadcast, com.google.android.conscrypt, com.google.android.documentsui, com.google.android.extservices, com.google.android.ipsec, com.google.android.media |
| ___etc___sysconfig/NikGapps-google-staged-installer-whitelist.xml | etc/sysconfig/NikGapps-google-staged-installer-whitelist.xml | 394 | False | True | com.android.vending, com.google.android.GoogleCamera |
| ___etc___sysconfig/NikGapps-preinstalled-packages-product-pixel-2017-and-newer.xml | etc/sysconfig/NikGapps-preinstalled-packages-product-pixel-2017-and-newer.xml | 12179 | False | True | android.autoinstalls.config.google.nexus, com.android.chrome, com.android.vending, com.android.wallpaper.livepicker, com.google.android.GoogleCamera, com.google.android.apps.adm, com.google.android.apps.ai.icons, com.google.android.apps.betterbug, com.google.android.apps.chromecast.app, com.google.android.apps.docs, com.google.android.apps.dreamliner, com.google.android.apps.maps |
| ___etc___sysconfig/adaptivecharging.xml | etc/sysconfig/adaptivecharging.xml | 334 | False | True |  |
| ___etc___sysconfig/contextual_search.xml | etc/sysconfig/contextual_search.xml | 470 | False | True |  |
| ___etc___sysconfig/d2d_cable_migration_feature.xml | etc/sysconfig/d2d_cable_migration_feature.xml | 136 | False | True |  |
| ___etc___sysconfig/dreamliner.xml | etc/sysconfig/dreamliner.xml | 321 | False | True |  |
| ___etc___sysconfig/google.xml | etc/sysconfig/google.xml | 9341 | True | True | com.android.phone, com.android.vending, com.google.android.apps.automotive.templates.host, com.google.android.apps.docs, com.google.android.apps.docs.editors.docs, com.google.android.apps.docs.editors.sheets, com.google.android.apps.docs.editors.slides, com.google.android.apps.maps, com.google.android.apps.photos, com.google.android.apps.plus, com.google.android.apps.safetyhub, com.google.android.apps.scone |
| ___etc___sysconfig/google_build.xml | etc/sysconfig/google_build.xml | 1106 | False | True |  |
| ___etc___sysconfig/nexus.xml | etc/sysconfig/nexus.xml | 4145 | False | True | com.android.ramdump, com.google.SSRestartDetector, com.google.android.apps.carrier.carrierwifi, com.google.android.apps.carrier.log, com.google.android.apps.tycho, com.google.android.carrier, com.google.android.connectivitymonitor, com.google.android.connectivitythermalpowermanager, com.google.android.gnsspixelmonitor, com.google.android.iwlan, com.google.android.tetheringentitlement, com.google.android.wfcactivation |
| ___etc___sysconfig/nga.xml | etc/sysconfig/nga.xml | 327 | False | True |  |
| ___etc___sysconfig/pixel_experience_2017.xml | etc/sysconfig/pixel_experience_2017.xml | 4192 | False | True | com.android.omadm.service, com.android.sdm.plugins.connmo, com.android.sdm.plugins.dcmo, com.android.sdm.plugins.diagmon, com.android.sdm.plugins.usccdm, com.android.settings, com.android.vzwomatrigger, com.google.ambient.streaming, com.google.android.apps.betterbug, com.google.android.apps.betterbug.partners, com.google.android.apps.internal.betterbug, com.google.android.apps.nbu.files |
| ___etc___sysconfig/quick_tap.xml | etc/sysconfig/quick_tap.xml | 303 | False | True |  |
| ___framework/com.google.android.dialer.support.jar | framework/com.google.android.dialer.support.jar | 942 | False | True |  |
| ___framework/com.google.android.maps.jar | framework/com.google.android.maps.jar | 323685 | False | True |  |
| ___lib/libjni_latinimegoogle.so | lib/libjni_latinimegoogle.so | 943652 | False | True |  |
| ___lib64/libgdx.so | lib64/libgdx.so | 291152 | False | True |  |
| ___lib64/libjni_latinimegoogle.so | lib64/libjni_latinimegoogle.so | 1112352 | False | True |  |
| ___priv-app___PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk | priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk | 191214429 | False | False |  |
| ___etc___permissions/com.google.android.gms.xml | etc/permissions/com.google.android.gms.xml | 27269 | False | True | com.google.android.gms |
| installer.sh | SCRIPT/UNKNOWN | 7804 | False | False |  |
| uninstaller.sh | SCRIPT/UNKNOWN | 2501 | False | False |  |

## Existing-path collision evidence

- etc/security/fsverity/gms_fsverity_cert.der: original SHA256 1a78f5d70b87441c7d13384179e377f4f3105be25814eef05cd95d1b736775b9; must never overwrite without explicit impact review
- etc/security/fsverity/play_store_fsi_cert.der: original SHA256 37aabd485044e3af6d84755268faf8392e226ca0d188be6a80335525ce0ec6ff; must never overwrite without explicit impact review
- etc/sysconfig/google.xml: original SHA256 1aba0a352cdd11cbf1afca71ee6afcfea0ab73f4a0ffd5aeb9e01fffb72da499; must never overwrite without explicit impact review

## Source-only decision

**No image changes approved by this preflight.** Inventory XMLs with package owners and permissions; Xiaomi platform permission grants and GApps module installer behavior may require adaptation.
Required next: compare requested privileged permissions against donor existing allowlists, confirm required XML fragments and potential duplicate permissions; inspect SDK37 PackageManager rules; only then prepare selective, reversible GmsCore-only stage.
SecurityCenter/ThemeManager are not modified; 21 China-market app candidates remain installed.
