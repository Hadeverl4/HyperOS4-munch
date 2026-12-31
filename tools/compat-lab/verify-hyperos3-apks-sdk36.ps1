param(
    [string]$InputJson = 'work/compat-lab/hyperos3-ref/selected-apks-v1/targeted-apk-audit-v1.json',
    [string]$OutputJson = 'logs/compat-lab/hyperos3-targeted-apk-sdk36-v2.json',
    [string]$OutputMd = 'logs/compat-lab/hyperos3-targeted-apk-sdk36-v2.md'
)
# Read-only evidence; original image/APK bytes are never edited.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$apksigner = Join-Path $env:LOCALAPPDATA 'Android\Sdk\build-tools\36.0.0\apksigner.bat'
if (!(Test-Path -LiteralPath $apksigner)) { throw 'Missing Android SDK Build Tools 36 apksigner' }
if (!(Test-Path -LiteralPath $InputJson)) { throw 'Missing original APK inventory' }
if (Test-Path -LiteralPath $OutputJson) { throw "Refusing to overwrite $OutputJson" }
if (Test-Path -LiteralPath $OutputMd) { throw "Refusing to overwrite $OutputMd" }
$original = Get-Content -LiteralPath $InputJson -Raw -Encoding UTF8 | ConvertFrom-Json
if ($original.status -ne 'READ_ONLY_TARGETED_APK_AUDIT') {throw 'Source report type unexpected'}
$sourceDir = (Resolve-Path -LiteralPath (Split-Path -Parent $InputJson)).Path
$results = New-Object System.Collections.ArrayList
foreach ($a in $original.entries) {
    if ($a.status -ne 'SOURCE_APK_EXPORTED') { continue }
    $rel = [string]$a.relativeApkPath
    if ($rel -match '(^/|^[A-Za-z]:|\.\.)') { throw "Unsafe relative filename $rel" }
    $file = Join-Path $sourceDir ($rel.Replace('/','\'))
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "APK missing: $file" }
    $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne $a.sha256) { throw "Source APK hash mismatch: $rel" }
    $previousErrorPreference = $ErrorActionPreference
    try {
      $ErrorActionPreference = 'Continue'
      $raw = & $apksigner verify --verbose --print-certs --min-sdk-version 37 $file 2>&1 | Out-String
      $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousErrorPreference }
    $verify = ($code -eq 0 -and $raw -match '(?m)^Verifies\s*$')
    $certs = @()
    $certPattern = 'Signer \((?:minSdkVersion=)?(\d+), maxSdkVersion=(\d+)\) certificate SHA-256 digest: ([0-9a-fA-F]{64})'
    foreach($m in [regex]::Matches($raw,$certPattern)) {
      $certs += [ordered]@{minSdk=[int]$m.Groups[1].Value;maxSdk=[int64]$m.Groups[2].Value;sha256=$m.Groups[3].Value.ToLowerInvariant()}
    }
    if($certs.Count -eq 0) {
      $m = [regex]::Match($raw,'Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]{64})')
      if($m.Success){$certs += [ordered]@{minSdk=$null;maxSdk=$null;sha256=$m.Groups[1].Value.ToLowerInvariant()}}
    }
    $effective = @($certs | Where-Object { $null -eq $_.minSdk -or ($_.minSdk -le 37 -and $_.maxSdk -ge 37) })
    $entry = [ordered]@{
      side=$a.side;directory=$a.directory;packageName=$a.packageName;targetSdkVersion=$a.targetSdkVersion
      sha256=$hash;relativeApkPath=$rel;verifiedForAndroid17=$verify;exitCode=$code
      signerForSdk37=$(if($effective.Count -gt 0){$effective[0].sha256}else{$null})
      allSignerCerts=$certs
      usesV3=($raw -match '(?m)^Verified using v3 scheme .*: true\s*$')
      usesV31=($raw -match '(?m)^Verified using v3\.1 scheme .*: true\s*$')
      sourceStampVerified=($raw -match '(?m)^Verified for SourceStamp: true\s*$')
      verificationError=$(if($verify){$null}else{($raw -split "\r?\n")[0..([Math]::Min(9,($raw -split "\r?\n").Count-1))] -join ' '})
    }
    [void]$results.Add([pscustomobject]$entry)
    Write-Output ('SDK37_CHECK '+$entry.side+' '+$entry.packageName+' PASS='+$verify+' CERT='+$entry.signerForSdk37)
}
$doc = [ordered]@{
  status='READ_ONLY_SDK36_APKSIGNER_VERIFICATION_API37'
  inputSource=$InputJson
  signerTool=$apksigner
  toolVersion='0.9 (Android SDK Build Tools 36.0.0)'
  verifiedCount=@($results|Where-Object {$_.verifiedForAndroid17}).Count
  totalCount=$results.Count
  note='Android17 APK signing verification only; package compatibility, runtime, shared UID, dependencies, boot, and security cannot be inferred. Older Docker apksigner misreported v3.1 Gboard.'
  entries=@($results)
}
$utf = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $root $OutputJson), (($doc|ConvertTo-Json -Depth 9) + [Environment]::NewLine), $utf)
$lines = @(
'# Android SDK 36 targeted HyperOS3 APK signature audit — v2',
'',
'For Android17 API37, using a modern v3.1-aware apksigner. Supersedes old Docker signer status for these APKs.',
'',
('| Verified | '+$doc.verifiedCount+' / '+$doc.totalCount+' |'),
'',
'| ROM | Package name | API37 signer valid? | Signer SHA256 |',
'|---|---|---|---|'
)
foreach($e in $results) {
 $s = if($e.signerForSdk37){$e.signerForSdk37}else{'unknown'}
 $lines += ('| '+$e.side+' | '+$e.packageName+' | '+$e.verifiedForAndroid17+' | '+$s+' |')
}
$lines += @('', 'Signature is one gate only. EU Xiaomi core apps may have different signing than CNXM and must NOT be transplanted as platform/shared UID packages.', 'No images modified, and not a bootable ROM.')
[System.IO.File]::WriteAllText((Join-Path $root $OutputMd), (($lines -join [Environment]::NewLine) + [Environment]::NewLine), $utf)
Write-Output ('SDK37_AUDIT_DONE '+$doc.verifiedCount+'/'+$doc.totalCount)
