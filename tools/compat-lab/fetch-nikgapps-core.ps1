param()
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$dir = Join-Path $project 'downloads\third-party'
$filename = 'NikGapps-core-arm64-17-20261119-signed.zip'
$url = 'https://downloads.sourceforge.net/project/nikgapps/Releases/Android-17/19-Nov-2026/NikGapps-core-arm64-17-20261119-signed.zip'
$officialSha256 = 'bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba'
$target = Join-Path $dir $filename
$temporary = $target + '.part'
$receipt = Join-Path $dir 'nikgapps-core-android17-source.json'
New-Item -ItemType Directory -Path $dir -Force | Out-Null
if (Test-Path $target) {
    $found = (Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash.ToLowerInvariant()
    if ($found -ne $officialSha256) { throw 'Existing NikGapps ZIP HASH DOES NOT MATCH the official SHA256; not overwriting' }
    Write-Output 'VERIFIED_EXISTING_NIKGAPPS_CORE'
} else {
    if (Test-Path $temporary) { throw 'Previous incomplete .part exists; inspect before retrying' }
    & curl.exe --location --fail --silent --show-error --connect-timeout 25 --max-time 900 --retry 2 --output $temporary $url
    if ($LASTEXITCODE -ne 0) { throw ('Download failed, curl exit ' + $LASTEXITCODE + '; any .part retained for inspection') }
    $found = (Get-FileHash -Algorithm SHA256 -LiteralPath $temporary).Hash.ToLowerInvariant()
    if ($found -ne $officialSha256) { throw ('Checksum mismatch. Observed ' + $found + ', expected ' + $officialSha256 + '. .part retained; NEVER install or unpack') }
    Move-Item -LiteralPath $temporary -Destination $target -ErrorAction Stop
    Write-Output 'DOWNLOADED_VERIFIED_NIKGAPPS_CORE'
}
$zip = Get-Item -LiteralPath $target
$meta = [ordered]@{
    status = 'EXTERNAL_PACKAGE_SOURCE_HASH_VERIFIED_NOT_INSTALLED'
    source = $url
    sourceSha256Page = 'https://sourceforge.net/projects/nikgapps/files/Releases/Android-17/19-Nov-2026/NikGapps-core-arm64-17-20261119-signed.zip/download'
    expectedSha256 = $officialSha256
    observedSha256 = $found
    bytes = $zip.Length
    sourceType = 'NikGapps official SourceForge release 2026-11-19, ARM64 Android17 Core'
    originalFirmwareModified = $false
    imageModified = $false
    installedOrExecuted = $false
    requiresMetadataInspection = $true
    explicitlyNotFlashablePort = $true
}
if (Test-Path $receipt) { throw 'Refuse to overwrite existing NikGapps receipt (ZIP already verified)' }
$meta | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receipt -Encoding UTF8
Write-Output ('NIKGAPPS_SHA256=' + $found + ' BYTES=' + $zip.Length)
