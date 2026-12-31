param()
# Download research-only official Xiaomi 17 Global recovery OTA. Does not execute updater/installer.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$dir=Join-Path $root 'downloads\third-party'
$url='https://bigota.d.miui.com/OS4.0.3.0.XPCMIXM/pudding_global-ota_full-OS4.0.3.0.XPCMIXM-user-17.0-fd90ee41a7.zip'
$filename='pudding_global-ota_full-OS4.0.3.0.XPCMIXM-user-17.0-fd90ee41a7.zip'
$path=Join-Path $dir $filename
$part=$path+'.part'
$receipt=Join-Path $dir 'pudding-global-android17-source.json'
$expectedLength=[int64]8524711280
$expectedMD5='fd90ee41a71310b9def1b6fbd482ccce'
New-Item -ItemType Directory -Force -Path $dir|Out-Null
if (Test-Path $path) {
    $n=(Get-Item -LiteralPath $path).Length
    if ($n -ne $expectedLength) { throw 'Existing Global source length mismatch; cannot overwrite' }
    $md5=(Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
    if ($md5 -ne $expectedMD5) { throw 'Existing Global source MD5 mismatch; cannot overwrite' }
    Write-Output 'VERIFIED_EXISTING_GLOBAL_OTA'
} else {
    & curl.exe --location --fail --silent --show-error --continue-at - --connect-timeout 30 --retry 3 --retry-delay 5 --speed-limit 1024 --speed-time 90 --output $part $url
    if ($LASTEXITCODE -ne 0) {
        throw ('Global OTA download incomplete, curl exit '+$LASTEXITCODE+
               '; partial file retained for safe resume and not a valid OTA')
    }
    $size=(Get-Item -LiteralPath $part).Length
    if ($size -ne $expectedLength) { throw ('Global OTA size mismatch '+$size+' expected '+$expectedLength) }
    $md5=(Get-FileHash -LiteralPath $part -Algorithm MD5).Hash.ToLowerInvariant()
    if ($md5 -ne $expectedMD5) { throw ('Global OTA MD5 mismatch '+$md5+'; partial retained and not installed') }
    Move-Item -LiteralPath $part -Destination $path -ErrorAction Stop
    Write-Output 'DOWNLOADED_VERIFIED_OFFICIAL_GLOBAL_OTA'
}
if (Test-Path $receipt) { throw 'Refusing to overwrite existing source receipt' }
$record=[ordered]@{
    status='XIAOMI_OFFICIAL_GLOBAL_OTA_HASH_VERIFIED_DATA_ONLY'
    device='pudding'
    target='Xiaomi 17 Global Android 17 HyperOS OS4.0.3.0.XPCMIXM'
    sourceUrl=$url
    bytes=$expectedLength
    expectedMD5=$expectedMD5
    measuredMD5=$md5
    externalReleaseListing='https://mirom.ezbox.idv.tw/en/phone/pudding/'
    originalChinaFirmwareUntouched=$true
    referenceZipUntouched=$true
    installerExecuted=$false
    imagesModified=$false
    phoneModified=$false
    verifiedGlobalSourceNotMunchFirmware=$true
}
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $receipt -Encoding UTF8
Write-Output ('OFFICIAL_GLOBAL_OTA_VALIDATED MD5='+$md5+' bytes='+$expectedLength)
