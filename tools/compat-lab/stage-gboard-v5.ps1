# Gboard-only exploratory staging for HyperOS4 CNXM munch product v5.
# DOES NOT rebuild EROFS, generate flash images, install APK or touch phone.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$src = Join-Path $root 'work/compat-lab/hyperos3-ref/selected-apks-v1/eu/app/LatinImeGoogle/LatinImeGoogle.apk'
$sourceReport = Join-Path $root 'logs/compat-lab/hyperos3-targeted-apk-sdk36-v2.json'
$priorInventory = Join-Path $root 'logs/compat-lab/globalization-apk-inventory-v1.json'
$recoverInventory = Join-Path $root 'logs/compat-lab/globalization-apk-recovery-v1.json'
$axmlInventory = Join-Path $root 'logs/compat-lab/globalization-axml-recovery-v1.json'
$v4overlay = Join-Path $root 'work/compat-lab/globalization-v4/overlay-product'
$stage = Join-Path $root 'work/compat-lab/globalization-v5'
$rel = 'app/LatinImeGoogle/LatinImeGoogle.apk'
$dest = Join-Path $stage ('overlay-product\'+($rel.Replace('/','\')))
$manifest = Join-Path $stage 'gboard-stage-v1.json'
$report = Join-Path $root 'logs/compat-lab/gboard-integration-preflight-v1.md'
if (!(Test-Path -LiteralPath $src -PathType Leaf)) {throw 'Source Gboard missing'}
if (!(Test-Path -LiteralPath $sourceReport)) {throw 'Source signing report missing'}
if (Test-Path -LiteralPath $stage) {throw "Refuse existing stage $stage"}
if (Test-Path -LiteralPath $report) {throw "Refuse existing report $report"}
if (!(Test-Path -LiteralPath (Join-Path $v4overlay 'priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk'))) {throw 'v4 baseline changed'}
if (Test-Path -LiteralPath (Join-Path $v4overlay $rel)) {throw 'Gboard already in v4 overlay'}
$results = Get-Content -LiteralPath $sourceReport -Raw -Encoding UTF8 | ConvertFrom-Json
if ($results.status -ne 'READ_ONLY_SDK36_APKSIGNER_VERIFICATION_API37') {throw 'Invalid signer report status'}
$matches = @($results.entries | Where-Object {$_.side -eq 'eu' -and $_.packageName -eq 'com.google.android.inputmethod.latin'})
if ($matches.Count -ne 1) {throw 'Gboard package missing or duplicated in source report'}
$a=$matches[0]
if (!$a.verifiedForAndroid17 -or $a.signerForSdk37 -ne '7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053') {throw 'API37 signature or signer gate failed'}
$hash = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
if ($hash -ne $a.sha256 -or (Get-Item -LiteralPath $src).Length -ne 81035948) {throw 'APK original source hash/size mismatch'}
foreach ($path in @($priorInventory,$recoverInventory,$axmlInventory)) {
  if (!(Test-Path -LiteralPath $path)) {throw "Missing original inventory $path"}
  $text = Get-Content -LiteralPath $path -Raw -Encoding UTF8
  if ($text.Contains('com.google.android.inputmethod.latin')) {throw "Potential duplicate original donor/stock APK package in $path"}
}
$parent = Split-Path -Parent $dest
New-Item -ItemType Directory -Path $parent -Force | Out-Null
Copy-Item -LiteralPath $src -Destination $dest -ErrorAction Stop
$copied = (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()
if ($copied -ne $hash) {throw 'Copied Gboard hash mismatch, stage must not be used'}
$record=[ordered]@{
  status='NON_FLASHABLE_GBOARD_ONLY_STAGED_PC_RESEARCH'
  device='Redmi K40S/POCO F4 munch'
  mainRom='pudding HyperOS4 CNXM Android17'
  build='v5 stage only; no EROFS image output'
  parentProduct='work/compat-lab/globalization-v4/out/product.img'
  signedApkSource='work/compat-lab/hyperos3-ref/selected-apks-v1/eu/app/LatinImeGoogle/LatinImeGoogle.apk'
  sourceRom='verified Xiaomi.eu Xiaomi17 pudding HyperOS3 (Android16), Google-signed Gboard'
  packageName='com.google.android.inputmethod.latin'
  targetSdk=37
  minSdk=26
  signerForSdk37=$a.signerForSdk37
  apkBytes=(Get-Item -LiteralPath $dest).Length
  sourceSha256=$hash
  stagedSha256=$copied
  stagedRelativePath=$rel
  nativeAbis=@('arm64-v8a')
  declaresVietnameseLocale=$true
  manifestSharedUid='not_observed_in_aapt2_xmltree'
  noOverlayRemovals=$true
  noImagesModified=$true
  noPhoneModified=$true
  installerExecuted=$false
  redistributionApproval='UNVERIFIED: research staging only, not for public redistribution'
  blockers=@('No Gboard boot-time or accessibility or speech input test','No Android17 ROM runtime verification','Whole ROM QA 8 release blockers')
}
$utf=New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($manifest,(($record|ConvertTo-Json -Depth 6)+[Environment]::NewLine),$utf)
$lines=@(
'# Gboard integration preflight — candidate staging v5 (PC-only)',
'',
'- Source: Google-signed com.google.android.inputmethod.latin APK from verified Xiaomi.eu Xiaomi17 HyperOS3 product; SDK36 apksigner verifies v3/v3.1 at Android17 API37.',
'- TargetSdk 37; minSdk 26; 15 arm64-v8a native .so files; Vietnamese locale resources declared; no sharedUserId string in 808-line manifest XML tree.',
'- No original donor/stock matching applicationId found in three previously generated APK inventories, and no conflicting Gboard file found in v4 overlay.',
'- Signed source APK SHA256: '+$hash+'. Staged copy SHA256: '+$copied+'.',
'- Location: work/compat-lab/globalization-v5/overlay-product/'+$rel,
'- Stage changes only one normal product/app APK. No deletion of MIUI security input method or other CN IMEs. No changes to product v4 EROFS, kernel, AVB or phone.',
'',
'## Limits',
'',
'This is NOT a validated Android17 package installation, not a bootable/flashable ROM and not permission to distribute Google proprietary APK. Dependencies, default IME selection, Google services runtime, full Vietnamese UI and all existing 8 release blockers require later checks.',
'',
'Next: compare hash against exact source, check staging manifest and Build Tools 36 signer, then optionally build and re-extract product v5 as separate unsigned offline test image. Do not overwrite v4 or enable forced removal/debloat.'
)
[System.IO.File]::WriteAllText($report,(($lines -join [Environment]::NewLine)+[Environment]::NewLine),$utf)
Write-Output ('STAGED_GBOARD_ONLY_OK SHA256='+$copied+' bytes='+$record.apkBytes)
Write-Output ('STAGING='+$stage)
Write-Output 'NOT_FLASHABLE'
