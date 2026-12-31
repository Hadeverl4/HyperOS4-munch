$ErrorActionPreference='Stop'
$downloads=Join-Path $PSScriptRoot 'downloads'
$name='pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip'
$original=Join-Path $downloads $name
$fresh=Join-Path $downloads ($name+'.fresh')
$expectedSize=8499174063L
$expectedMD5='5d79a7942cbaa8b7a9ce0ed188823286'
$url='https://cdnorg.d.miui.com/OS4.0.6.0.XPCCNXM/'+$name
if (Test-Path -LiteralPath $original) {
    $origSize=(Get-Item -LiteralPath $original).Length
    if ($origSize -eq $expectedSize) {
        $origMD5=(Get-FileHash -LiteralPath $original -Algorithm MD5).Hash.ToLowerInvariant()
        if ($origMD5 -eq $expectedMD5) {Write-Host 'Already verified donor, no download required'; exit 0}
        Write-Warning "Existing donor has wrong MD5 ($origMD5). It will not be overwritten until fresh download is verified."
    }
}
if (Test-Path -LiteralPath $fresh) {
    $freshSize=(Get-Item -LiteralPath $fresh).Length
    if ($freshSize -gt $expectedSize) { throw "Unexpected oversized fresh file: $freshSize" }
}
Write-Host "Fetching donor to separate temporary file: $fresh"
& curl.exe --fail --location --retry 8 --retry-delay 5 --connect-timeout 30 --continue-at - --output $fresh $url
if ($LASTEXITCODE -ne 0){throw "curl failed ($LASTEXITCODE); rerun script to resume fresh download"}
if ((Get-Item -LiteralPath $fresh).Length -ne $expectedSize) {throw 'Fresh download has incorrect size'}
$md5=(Get-FileHash -LiteralPath $fresh -Algorithm MD5).Hash.ToLowerInvariant()
if ($md5 -ne $expectedMD5) {throw "Fresh donor MD5 mismatch: $md5 expected $expectedMD5; file is retained for investigation"}
$quarantine=Join-Path $downloads 'quarantine'
New-Item -ItemType Directory -Force -Path $quarantine | Out-Null
if (Test-Path -LiteralPath $original) {
    $backup=Join-Path $quarantine ($name+'.bad-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
    Move-Item -LiteralPath $original -Destination $backup -ErrorAction Stop
    Write-Host "Old donor quarantined at: $backup"
}
Move-Item -LiteralPath $fresh -Destination $original -ErrorAction Stop
Write-Host "VERIFIED: donor MD5 $md5"
