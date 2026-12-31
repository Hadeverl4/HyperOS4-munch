param()
# Download research-only official Xiaomi 17 Global recovery OTA OS4.0.4.0.XPCMIXM (M4 Global rebase source).
# Does not execute updater/installer. Resumable (.part kept on failure). Never overwrites a verified file.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$dir=Join-Path $root 'downloads\third-party'
$filename='pudding_global-ota_full-OS4.0.4.0.XPCMIXM-user-17.0-2e9b7e616b.zip'
$url='https://cdnorg.d.miui.com/OS4.0.4.0.XPCMIXM/'+$filename
$path=Join-Path $dir $filename
$part=$path+'.part'
$receipt=Join-Path $dir 'pudding-global-404-source.json'
$expectedLength=[int64]8525265107          # HTTP HEAD Content-Length, cdnorg.d.miui.com, 2026-12-06
$expectedMD5='2e9b7e616bb7ceed8c966414bc9bf8f8'  # tracker-reported MD5; first 10 hex = filename suffix
New-Item -ItemType Directory -Force -Path $dir|Out-Null
if (Test-Path $path) {
    $n=(Get-Item -LiteralPath $path).Length
    if ($n -ne $expectedLength) { throw 'Existing file length mismatch; refusing to overwrite' }
    $md5=(Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
    if ($md5 -ne $expectedMD5) { throw 'Existing file MD5 mismatch; refusing to overwrite' }
    Write-Output 'VERIFIED_EXISTING_GLOBAL_OTA_404'
} else {
    & curl.exe --location --fail --silent --show-error --continue-at - --connect-timeout 30 --retry 5 --retry-delay 10 --speed-limit 1024 --speed-time 120 --output $part $url
    if ($LASTEXITCODE -ne 0) { throw ('Download incomplete, curl exit '+$LASTEXITCODE+'; .part kept for resume, not a valid OTA') }
    $size=(Get-Item -LiteralPath $part).Length
    if ($size -ne $expectedLength) { throw ('Size mismatch '+$size+' expected '+$expectedLength+'; .part kept') }
    $md5=(Get-FileHash -LiteralPath $part -Algorithm MD5).Hash.ToLowerInvariant()
    if ($md5 -ne $expectedMD5) { throw ('MD5 mismatch '+$md5+'; .part kept, not used') }
    Move-Item -LiteralPath $part -Destination $path -ErrorAction Stop
    Write-Output 'DOWNLOADED_VERIFIED_OFFICIAL_GLOBAL_OTA_404'
}
if (-not (Test-Path $receipt)) {
    [ordered]@{
        status='XIAOMI_OFFICIAL_GLOBAL_OTA_HASH_VERIFIED_DATA_ONLY'
        device='pudding'; build='OS4.0.4.0.XPCMIXM'; androidVersion=17
        sourceUrl=$url; bytes=$expectedLength; expectedMD5=$expectedMD5; measuredMD5=$md5
        installerExecuted=$false; imagesModified=$false; phoneModified=$false; notTargetMunchFirmware=$true
    } | ConvertTo-Json | Set-Content -LiteralPath $receipt -Encoding UTF8
}
Write-Output ('OFFICIAL_GLOBAL_OTA_404_VALIDATED MD5='+$md5+' bytes='+$expectedLength)
