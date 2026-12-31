# Android binary XML direct recovery of previously unreadable APK manifests

SHA256-pinned original donor/stock APKs, parsed in a bounded offline AXML parser. No APK execution, no firmware or image changes.

Starting with 25 AAPT2 unresolved, recovered 23, still unresolved 2.

| APK | Manifest package | Status |
|---|---|---|
| donor-mi_ext/product/app/messaging/messaging.apk | ? | UNRESOLVED |
| donor-mi_ext/system/priv-app/SystemHelper/SystemHelper.apk | ? | UNRESOLVED |
| donor-product/app/RideModeAudio/RideModeAudio.apk | com.qualcomm.qti.ridemodeaudio | AXML_RECOVERED |
| donor-product/pangu/system/app/Nfc_st/Nfc_st.apk | com.android.nfc | AXML_RECOVERED |
| donor-product/priv-app/ImsServiceEntitlement/ImsServiceEntitlement.apk | com.android.imsserviceentitlement | AXML_RECOVERED |
| donor-product/priv-app/SettingsIntelligence/SettingsIntelligence.apk | com.android.settings.intelligence | AXML_RECOVERED |
| donor-system/app/KeyChain/KeyChain.apk | com.android.keychain | AXML_RECOVERED |
| donor-system/app/SimAppDialog/SimAppDialog.apk | com.android.simappdialog | AXML_RECOVERED |
| donor-system/app/Stk/Stk.apk | com.android.stk | AXML_RECOVERED |
| donor-system/framework/framework-res.apk | android | AXML_RECOVERED |
| donor-system/priv-app/ContactsProvider/ContactsProvider.apk | com.android.providers.contacts | AXML_RECOVERED |
| donor-system/priv-app/DeviceAsWebcam/DeviceAsWebcam.apk | com.android.DeviceAsWebcam | AXML_RECOVERED |
| donor-system/priv-app/ManagedProvisioning/ManagedProvisioning.apk | com.android.managedprovisioning | AXML_RECOVERED |
| donor-system/priv-app/MtpService/MtpService.apk | com.android.mtp | AXML_RECOVERED |
| donor-system/priv-app/SoundPicker/SoundPicker.apk | com.android.soundpicker | AXML_RECOVERED |
| donor-system/priv-app/Telecom/Telecom.apk | com.android.server.telecom | AXML_RECOVERED |
| donor-system_ext/app/AccessibilityMenu/AccessibilityMenu.apk | com.android.systemui.accessibility.accessibilitymenu | AXML_RECOVERED |
| donor-system_ext/app/MiuiPrintSpooler/MiuiPrintSpooler.apk | com.android.printspooler | AXML_RECOVERED |
| donor-system_ext/priv-app/EmergencyInfo/EmergencyInfo.apk | com.android.emergency | AXML_RECOVERED |
| donor-system_ext/priv-app/HyperPhone/HyperPhone.apk | com.xiaomi.phone | AXML_RECOVERED |
| donor-system_ext/priv-app/MiIntentResolver/MiIntentResolver.apk | com.android.intentresolver | AXML_RECOVERED |
| donor-system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk | com.android.systemui | AXML_RECOVERED |
| donor-system_ext/priv-app/MiuiVpnDialogs/MiuiVpnDialogs.apk | com.android.vpndialogs | AXML_RECOVERED |
| donor-system_ext/priv-app/Settings/Settings.apk | com.android.settings | AXML_RECOVERED |
| donor-system_ext/priv-app/StorageManager/StorageManager.apk | com.android.storagemanager | AXML_RECOVERED |

Only manifest XML is decoded, not resource-table locale coverage, privileged permissions or dynamic dependencies.
Archive names ending APK that are not ZIP/valid manifest must remain UNKNOWN, never auto-deleted.
