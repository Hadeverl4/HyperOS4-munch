# HyperOS3 China versus Xiaomi.eu — APK container directory comparison

**Corrected v2:** v1 missed the nested /system/{app,priv-app} path and is superseded by this report.

**Read-only, directory-level evidence only.** Entries are directory names, NOT verified Android package identities.
Do not delete or replace apps based on this report. Source images unchanged.

Total entries in selected app directories: China **281**, EU **256**; China-only **121**, EU-only **96** (directory-name differences, not verified app changes).

| Partition / directory | China | EU | China-only | EU-only |
|---|---:|---:|---:|---:|
| system/app | 18 | 17 | 3 | 2 |
| system/priv-app | 38 | 36 | 3 | 1 |
| system/data-app | 0 | 0 | 0 | 0 |
| system_ext/app | 34 | 35 | 3 | 4 |
| system_ext/priv-app | 37 | 39 | 2 | 4 |
| system_ext/data-app | 0 | 0 | 0 | 0 |
| product/app | 87 | 74 | 56 | 43 |
| product/priv-app | 36 | 46 | 23 | 33 |
| product/data-app | 31 | 9 | 31 | 9 |

## Directory-name differences

### system/app
China-only: BasicDreams, ExtShared, PrintRecommendationService
EU-only: GoogleExtShared, GooglePrintRecommendationService

### system/priv-app
China-only: DocumentsUIGoogleMiuiCn, PartnerBookmarksProvider, SoundPicker
EU-only: DocumentsUIGoogle

### system/data-app
China-only: (none)
EU-only: (none)

### system_ext/app
China-only: BluetoothExtension, MiuiPrintSpooler, digitalkey
EU-only: CrossDeviceServiceBroker, MiuiBluetooth, Nfc_st, PrintSpooler

### system_ext/priv-app
China-only: MiIntentResolver, MiuiVpnDialogs
EU-only: GoogleFeedback, IntentResolver, SetupWizard, VpnDialogs

### system_ext/data-app
China-only: (none)
EU-only: (none)

### product/app
China-only: AiasstVision, AnalyticsCore, CameraTools_beta, CarWith, ContentCatcherOS3_1, FidoAuthen2, FusedLocationProvider, GoogleExtShared, GooglePrintRecommendationService, HybridPlatform, LyraWOS3CN, MINextpay, MIS, MITSMClient, MIUIAccessibility, MIUIAiasstService, MIUICloudService, MIUIFileExplorer, MIUIFrequentPhrase, MIUIGuardProvider, MIUIMiCloudSync, MIUINotificationCenterT, MIUIReporter, MIUIScreenshot, MIUISecurityAdd, MIUISecurityInputMethod, MIUISuperMarket, MIUISystemUIPlugin, MIUIThemeManager, MIUITouchAssistant, MIUIXiaomiAccount, MIUIgreenguard, MSA, MiAONServiceW, MiBugReportOS3, MiGameService_GameAI, MiLinkOS3Cn, MiuiCredentialManager, ModuleMetadata, Music, PaymentService, SecurityOnetrackService, SogouIME, SwitchAccess, ThirdAppAssistant, UPTsmService, VoiceAssistAndroidT, VoiceTrigger, WMService, WallpaperOS3, XMSFKeeperAll, XiaoaiRecommendation, XiaomiSimActivateServiceCn, com.xiaomi.macro, split-XiaomiServiceFrameworkCN, system
EU-only: AiAsstVision, Calculator, CameraTools, CloudService, CredentialManager, DeskClock, Email, FidoAuthen, FileExplorer, GoogleCalendarSyncAdapter, GoogleContactsSyncAdapter, GoogleTTS, GuardProvider, Health, Joyose, LatinImeGoogle, MiAONService, MiCloudSync, MiConnectService, MiDrive, MiGalleryLockscreen, MiLinkService, MiMediaEditor, MiuiBugReport, MiuiCompass, MiuiContentCatcher, MiuiFrequentPhrase, MiuiMacro, MiuiScreenRecorder, MiuiScreenshot, MiuiSystemUIPlugin, MiuiWallpaper, ModuleMetadataGoogle, Notes, NotificationCenter, SecurityAdd, ThemeManager, TouchAssistant, XiaomiAccount, XiaomiServiceFramework, XiaomiSimActivateService, XmsfKeeper, wps-lite

### product/priv-app
China-only: GooglePlayServicesUpdater, MISettings, MIShare, MIUIAICR, MIUIAod, MIUIBrowser, MIUICloudBackup, MIUIContactsT, MIUIContentExtension, MIUIFindDeviceCN, MIUIPackageInstaller, MIUIPersonalAssistantPhoneOS3, MIUIQuickSearchBox, MIUISecurityCenter, MIUIYellowPage, MetokNLP, MiGameCenterSDKService, MiniGameService, MirrorOS3, MiuiMms, NewCall, RegService, Toolbox
EU-only: AndroidAutoStub, AppFinder, Calendar, CleanMaster, CloudBackup, Contacts, DeviceIntegrationService, DownloadProviderUi, EsimLPA, FamilyLinkParentalControls, GooglePartnerSetup, GoogleRestore, HotwordEnrollmentXGoogleHEXAGON_WIDEBAND, HotwordEnrollmentYGoogleHEXAGON_WIDEBAND, LinkToWindows, MiAICR, MiService, MiSettings, MiShare, Mirror, MiuiAccessibility, MiuiAod, MiuiGallery, MiuiPackageInstaller, MiuiScanner, Mms, PersonalAssistant, Phonesky, SecurityCenter, SoundRecorder, Velvet, Weather, XiaomiEUExt

### product/data-app
China-only: BaiduIME, DownloadProviderUi, MIGalleryLockscreen, MIMediaEditor, MIService, MIUICalculator, MIUICalendar, MIUICleanMaster, MIUICompass, MIUIDeskClock, MIUIEmail, MIUIFindMy, MIUIGallery, MIUIHuanji, MIUIMiDrive, MIUINotes, MIUIScreenRecorder, MIUISecurityManager, MIUISoundRecorderTargetSdk30, MIUIThemeStore, MIUIVirtualSim, MIUIWeather, MIUIXiaoAiSpeechEngine, MiuiPassword, MiuiScanner, OS2VipAccount, SmartHome, VoiceAssistProxy, XMRemoteController, iFlytekIME, wps-lite
EU-only: MiBrowser, MiuiVideoPlayer, Music, SuperWallpaperEarth, SuperWallpaperGeometry, SuperWallpaperMars, SuperWallpaperMoon, SuperWallpaperSaturn, SuperWallpaperSnowmountain

## Next validation
Read package manifest identifiers, APK signatures, permission XML, sharedUserId, locale resources and GMS dependencies from the exact matching images before designing any HyperOS4 changes.
No image built, no deletion, no change to phone. Existing ROM QA release blockers remain.
