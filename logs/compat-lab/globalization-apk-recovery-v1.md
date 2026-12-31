# AAPT2 fallback APK manifest recovery — donor Android 17

Source-only, original-file SHA256 verified. Not executable/APK-runtime/translation validation.

Original APKs: 745; aapt1 parsed 648; aapt2 recovered 72/97 additional manifests; unresolved 25.

## Donor Google packages by actual Android package name

- Play Store (com.android.vending): donor-product/priv-app/GooglePlayServicesUpdater/GooglePlayServicesUpdater.apk
- Google Services Framework (com.google.android.gsf): donor-system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk
- Google Play services (com.google.android.gms): not found within scoped partition extract
- Google Account Manager (com.google.android.gsf.login): not found within scoped partition extract

## Still unresolved

- donor-mi_ext/product/app/messaging/messaging.apk: NOT_ZIP
- donor-mi_ext/system/priv-app/SystemHelper/SystemHelper.apk: NOT_ZIP
- donor-product/app/RideModeAudio/RideModeAudio.apk: x010100b5
aapt2 E 11-21 01:45:02    11    11 Entry offset at index 253 points outside the Type's boundaries
aapt2 E 11-21 01:45:02    11    11 Index 254 points to entry with unaligned offset 0x7f010005
aapt2 E 11-21 01:45:02    11    11 Entry offset at index 255 points outside the Type's boundaries

- donor-product/pangu/system/app/Nfc_st/Nfc_st.apk: pt2 E 11-21 01:45:08    22    22 Entry at index 5 extends beyond Type's boundaries
aapt2 E 11-21 01:45:08    22    22 Entry at index 6 extends beyond Type's boundaries
/content/donor-product/pangu/system/app/Nfc_st/Nfc_st.apk: error: failed to find resource name for overlayable resource 0x7f050007.

- donor-product/priv-app/ImsServiceEntitlement/ImsServiceEntitlement.apk: o entry with unaligned offset 0x78ac78a5
aapt2 E 11-21 01:45:08    23    23 Index 808 points to entry with unaligned offset 0x78cf78bf
aapt2 E 11-21 01:45:08    23    23 Index 809 points to entry with unaligned offset 0x000078df
aapt2 E 11-21 01:45:08    23    23 Entry at index 810 is too small (0)

- donor-product/priv-app/SettingsIntelligence/SettingsIntelligence.apk:    24 Index 100 points to entry with unaligned offset 0x030801c6
error: illegal map type 'color' (6).
/content/donor-product/priv-app/SettingsIntelligence/SettingsIntelligence.apk: error: failed to parse value for resource com.android.settings.intelligence:color/ (0x7f050065) with configuration ''.

- donor-system/app/KeyChain/KeyChain.apk: et 0x5c285c1e
aapt2 E 11-21 01:45:14    33    33 Index 692 points to entry with unaligned offset 0x5c545c3e
aapt2 E 11-21 01:45:14    33    33 Entry offset at index 693 points outside the Type's boundaries
aapt2 E 11-21 01:45:14    33    33 Index 694 points to entry with unaligned offset 0x00005c7e

- donor-system/app/SimAppDialog/SimAppDialog.apk: ype's boundaries
aapt2 E 11-21 01:45:18    36    36 Index 59 points to entry with unaligned offset 0x000001f7
aapt2 E 11-21 01:45:18    36    36 Index 60 points to entry with unaligned offset 0x010302d2
aapt2 E 11-21 01:45:18    36    36 Entry offset at index 62 points outside the Type's boundaries

- donor-system/app/Stk/Stk.apk: 0x7f13000d
aapt2 E 11-21 01:45:24    37    37 Entry offset at index 1573 points outside the Type's boundaries
aapt2 E 11-21 01:45:24    37    37 Index 1574 points to entry with unaligned offset 0x0000277d
aapt2 E 11-21 01:45:24    37    37 Index 1575 points to entry with unaligned offset 0x7f130007

- donor-system/framework/framework-res.apk: 
aapt2 E 11-21 01:45:38    39    39 Index 617 points to entry with unaligned offset 0x030a21ae
error: illegal map type 'color' (6).
/src/work/compat-lab/donor-system-full/system/framework/framework-res.apk: error: failed to parse value for resource android:color/ (0x0106026a) with configuration ''.

- donor-system/priv-app/ContactsProvider/ContactsProvider.apk: Type's boundaries
aapt2 E 11-21 01:45:40    45    45 Index 9 points to entry with unaligned offset 0x00a900a2
aapt2 E 11-21 01:45:40    45    45 Entry offset at index 10 points outside the Type's boundaries
aapt2 E 11-21 01:45:40    45    45 Index 11 points to entry with unaligned offset 0x00c500be

- donor-system/priv-app/DeviceAsWebcam/DeviceAsWebcam.apk: 's boundaries
aapt2 E 11-21 01:45:40    46    46 Index 349 points to entry with unaligned offset 0x00000643
aapt2 E 11-21 01:45:40    46    46 Index 350 points to entry with unaligned offset 0x010301f6
aapt2 E 11-21 01:45:40    46    46 Entry offset at index 352 points outside the Type's boundaries

- donor-system/priv-app/ManagedProvisioning/ManagedProvisioning.apk: 's boundaries
aapt2 E 11-21 01:45:50    55    55 Index 841 points to entry with unaligned offset 0x010100b5
aapt2 E 11-21 01:45:50    55    55 Entry offset at index 842 points outside the Type's boundaries
aapt2 E 11-21 01:45:50    55    55 Index 843 points to entry with unaligned offset 0x7f010019

- donor-system/priv-app/MtpService/MtpService.apk: 's boundaries
aapt2 E 11-21 01:45:56    57    57 Index 281 points to entry with unaligned offset 0x000003a7
aapt2 E 11-21 01:45:56    57    57 Index 282 points to entry with unaligned offset 0x010301ed
aapt2 E 11-21 01:45:56    57    57 Entry offset at index 284 points outside the Type's boundaries

- donor-system/priv-app/SoundPicker/SoundPicker.apk: et 0x0d5e0d5a
aapt2 E 11-21 01:46:03    64    64 Index 174 points to entry with unaligned offset 0x0d660d62
aapt2 E 11-21 01:46:03    64    64 Index 175 points to entry with unaligned offset 0x00000d6d
aapt2 E 11-21 01:46:03    64    64 Entry offset at index 176 points outside the Type's boundaries

- donor-system/priv-app/Telecom/Telecom.apk: offset 0x02990271
aapt2 E 11-21 01:46:12    67    67 Index 9 points to entry with unaligned offset 0x031602c7
aapt2 E 11-21 01:46:12    67    67 Entry offset at index 10 points outside the Type's boundaries
aapt2 E 11-21 01:46:12    67    67 Index 11 points to entry with unaligned offset 0x035f0346

- donor-system_ext/app/AccessibilityMenu/AccessibilityMenu.apk: oundaries
aapt2 E 11-21 01:46:14    71    71 Entry offset at index 789 points outside the Type's boundaries
aapt2 E 11-21 01:46:14    71    71 Entry offset at index 790 points outside the Type's boundaries
aapt2 E 11-21 01:46:14    71    71 Index 791 points to entry with unaligned offset 0x452fffff

- donor-system_ext/app/MiuiPrintSpooler/MiuiPrintSpooler.apk: s boundaries
aapt2 E 11-21 01:46:26    75    75 Index 30 points to entry with unaligned offset 0x000008b7
aapt2 E 11-21 01:46:26    75    75 Entry offset at index 31 points outside the Type's boundaries
aapt2 E 11-21 01:46:26    75    75 Entry offset at index 32 points outside the Type's boundaries

- donor-system_ext/priv-app/EmergencyInfo/EmergencyInfo.apk: 0x00000001
aapt2 E 11-21 01:46:40    84    84 Index 1454 points to entry with unaligned offset 0x01010095
aapt2 E 11-21 01:46:40    84    84 Entry offset at index 1455 points outside the Type's boundaries
aapt2 E 11-21 01:46:40    84    84 Index 1456 points to entry with unaligned offset 0x00000e02

- donor-system_ext/priv-app/HyperPhone/HyperPhone.apk: oundaries
aapt2 E 11-21 01:46:52    87    87 Index 808 points to entry with unaligned offset 0x7f04060a
aapt2 E 11-21 01:46:52    87    87 Entry offset at index 809 points outside the Type's boundaries
aapt2 E 11-21 01:46:52    87    87 Entry offset at index 811 points outside the Type's boundaries

- donor-system_ext/priv-app/MiIntentResolver/MiIntentResolver.apk: ntry with unaligned offset 0x7f0401bd
aapt2 E 11-21 01:47:01    88    88 Entry offset at index 946 points outside the Type's boundaries
/src/work/compat-lab/donor-system_ext-full/priv-app/MiIntentResolver/MiIntentResolver.apk: error: failed to find resource name for overlayable resource 0x7f05000c.

- donor-system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk: 9    89    89 Index 3253 points to entry with unaligned offset 0x03080f9e
error: illegal map type 'color' (6).
/src/work/compat-lab/donor-system_ext-full/priv-app/MiuiSystemUI/MiuiSystemUI.apk: error: failed to parse value for resource com.android.systemui:color/ (0x7f060cb6) with configuration ''.

- donor-system_ext/priv-app/MiuiVpnDialogs/MiuiVpnDialogs.apk: 's boundaries
aapt2 E 11-21 01:47:23    90    90 Index 439 points to entry with unaligned offset 0x00001357
aapt2 E 11-21 01:47:23    90    90 Index 440 points to entry with unaligned offset 0x7f110021
aapt2 E 11-21 01:47:23    90    90 Entry offset at index 442 points outside the Type's boundaries

- donor-system_ext/priv-app/Settings/Settings.apk: 47:58    95    95 Index 11260 points to entry with unaligned offset 0x03086f2a
error: illegal map type 'string' (21).
/src/work/compat-lab/donor-system_ext-full/priv-app/Settings/Settings.apk: error: failed to parse value for resource com.android.settings:string/ (0x7f152bfd) with configuration ''.

- donor-system_ext/priv-app/StorageManager/StorageManager.apk: offset 0x8c688c5e
aapt2 E 11-21 01:48:01    96    96 Index 952 points to entry with unaligned offset 0x8c7c8c75
aapt2 E 11-21 01:48:01    96    96 Index 953 points to entry with unaligned offset 0x8c9f8c8f
aapt2 E 11-21 01:48:01    96    96 Index 954 points to entry with unaligned offset 0x00008caf


## Limits

- Presence of an AndroidManifest is not proof that APK runs on Android 17/munch.
- AAPT2 XML attributes do not establish Vietnamese resource coverage for recovered packages.
- Play Store and GSF must be considered with main Google Play services and signature/permission chain.
- No source firmware, staged images, packages or physical handset modified.
