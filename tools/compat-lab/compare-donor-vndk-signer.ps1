param()
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$tool=Join-Path $env:LOCALAPPDATA 'Android\Sdk\build-tools\36.0.0\apksigner.bat'
$source=Join-Path $root 'work\compat-lab\donor-system_ext-full\apex\com.android.vndk.v34.apex'
$expected='e6dce9a41f4709ccc90554609a9d10f9983f3fab7e0acc65ac0871e3e83f182d'
if(!(Test-Path $source) -or !(Test-Path $tool)){throw 'Missing donor VNDK34 APEX or official SDK tool'}
$hash=(Get-FileHash $source -Algorithm SHA256).Hash.ToLowerInvariant()
if($hash -ne $expected){throw ('Unexpected donor VNDK34 SHA256 '+$hash)}
$known=Get-Content (Join-Path $root 'logs\compat-lab\vndk30-apk-signatures.json') -Encoding UTF8 -Raw|ConvertFrom-Json
$expectedSigner=$known.packages[0].results[0].certificateSha256
if($known.packages[1].results[0].certificateSha256 -ne $expectedSigner){throw 'VNDK30 signer comparison invalid'}
$ErrorActionPreference='Continue'
try {$output=& $tool verify --verbose --print-certs --min-sdk-version 37 $source 2>$null;$rc=$LASTEXITCODE}
finally {$ErrorActionPreference='Stop'}
$lines=@($output|ForEach-Object{$_.ToString()}|Where-Object {$_ -match '^(Verifies|Verified using |Number of signers:|Signer #1 certificate SHA-256 digest:|Signer #1 certificate DN:|Signer #1 public key SHA-256 digest:)'})
if($rc -ne 0 -or $lines -notcontains 'Verifies' -or $lines -notcontains 'Verified using v3 scheme (APK Signature Scheme v3): true'){throw ('Donor APK signature invalid RC '+$rc)}
$cert=($lines|Where-Object{$_ -like 'Signer #1 certificate SHA-256 digest:*'}|Select-Object -First 1).Split(':')[-1].Trim().ToLowerInvariant()
if($cert -ne $expectedSigner){throw ('Donor VNDK34 signing certificate differs from VNDK30: '+$cert)}
$r=[ordered]@{status='SIGNED_APK_CERTIFICATE_MATCH_ONLY_NOT_ANDROID17_APEX_TRUST';source='Xiaomi17 pudding Android17 system_ext VNDK34';sourceApexSha256=$hash;sourceBytes=(Get-Item $source).Length;signerCertificateSha256=$cert;comparedVndk30CertificateSha256=$expectedSigner;apkVerifiedAtApi37=$true;v3SignatureVerified=$true;evidence=$lines;limits=@('Xiaomi17 VNDK34 APK and munch VNDK30 share Xiaomi signer certificate','APEX vbmeta public key may differ; signer identity is distinct from APEX trust store or service activation','No original ROM or physical device modified')}
$dir=Join-Path $root 'logs\compat-lab'
$r|ConvertTo-Json -Depth 8|Set-Content -Encoding UTF8 (Join-Path $dir 'donor-vndk34-apk-signer.json')
@('# Xiaomi17 Android17 VNDK34 APK signer vs stock munch VNDK30','',
'- Android17 donor VNDK34 APK v3 signature: **PASS** with official SDK apksigner at API37.',
('- Exact Xiaomi/MIUI APK signing certificate SHA256: ' + $cert + '.'),
'- Signer certificate is **identical** to stock munch and KiProject VNDK30 APK signers.',
'- This proves certificate identity only, **not** Android17 VNDK30 APEX activation or payload-key trust.',
'',
'## Limits',('- Package source SHA256: '+$hash+'.'),'- APEX payload AVB key, linker namespace and runtime remain separately gated.') |Set-Content -Encoding UTF8 (Join-Path $dir 'donor-vndk34-apk-signer.md')
Write-Output ('DONOR_VNDK34_APK_PASS CERT_MATCH='+($cert -eq $expectedSigner)+' SOURCE_SHA256='+$hash)
