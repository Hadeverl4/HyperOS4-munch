param()
$ErrorActionPreference='Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$apksigner = Join-Path $env:LOCALAPPDATA 'Android\Sdk\build-tools\36.0.0\apksigner.bat'
if (!(Test-Path -LiteralPath $apksigner)) { throw "Official Android SDK apksigner missing" }
$reference = Get-Content (Join-Path $root 'logs\compat-lab\vndk30-stock-vs-kiproject.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$inputs = @(
  @{ name='munch-stock'; rel='work\compat-lab\stock-system_ext-full\apex\com.android.vndk.v30.apex'; expected=$reference.sources.stock.apexSHA256 },
  @{ name='kiproject'; rel='work\compat-lab\com.android.vndk.v30.apex'; expected=$reference.sources.KiProject.apexSHA256 }
)
$report = [ordered]@{ tool='Official Android SDK Build Tools 36.0.0 apksigner.bat'; status='APK_SIGNATURE_VALID_NO_PLATFORM_TRUST_CLAIM'; packages=@(); caveats=@(
  'APK signature verification is cryptographic; it does not prove trust by Xiaomi 17 Android 17 APEX manager',
  'Apex payload AVB signature and APK outer signature are separate security layers',
  'Android17 runtime activation and linker compatibility remain untested'
) }
foreach($entry in $inputs) {
  $file = Join-Path $root $entry.rel
  if (!(Test-Path -LiteralPath $file)) { throw "Missing expected source $($entry.name)" }
  $hash=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne $entry.expected.ToLowerInvariant()) { throw "APK SHA256 changed for $($entry.name)" }
  $runs=@()
  foreach($minSdk in @(30,37)) {
    # Java 24 can print benign native-access warnings to stderr even on success.
    # Do not treat those warnings as verification failure; rely on exit code and
    # full official apksigner stdout instead. Nonzero exit remains fatal.
    $ErrorActionPreference='Continue'
    try {
      $output= & $apksigner verify --verbose --print-certs --min-sdk-version $minSdk $file 2>$null
      $rc=$LASTEXITCODE
    } finally {
      $ErrorActionPreference='Stop'
    }
    $lines=@($output|ForEach-Object {$_.ToString()}|Where-Object {$_ -match '^(Verifies|Verified using |Number of signers:|Signer #1 certificate SHA-256 digest:|Signer #1 certificate DN:|Signer #1 public key SHA-256 digest:)'})
    if ($rc -ne 0 -or $lines -notcontains 'Verifies') { throw "APK verify failed for $($entry.name) sdk=$minSdk exit=$rc" }
    $certificate=$lines | Where-Object {$_ -like 'Signer #1 certificate SHA-256 digest:*'} | Select-Object -First 1
    $public=$lines | Where-Object {$_ -like 'Signer #1 public key SHA-256 digest:*'} | Select-Object -First 1
    if(!$certificate -or !$public){throw "Certificate fingerprint missing $($entry.name) sdk=$minSdk"}
    $runs+= [ordered]@{
      minimumSdkVersion=$minSdk;verified=$true
      v3Scheme=($lines -contains 'Verified using v3 scheme (APK Signature Scheme v3): true')
      signerCount=1
      certificateSha256=$certificate.Split(':')[-1].Trim().ToLowerInvariant()
      signerPublicKeySha256=$public.Split(':')[-1].Trim().ToLowerInvariant()
      evidence=$lines
    }
  }
  $report.packages+= [ordered]@{label=$entry.name; sha256=$hash; size=(Get-Item $file).Length; results=$runs}
}
$a=$report.packages[0];$b=$report.packages[1]
if($a.results[0].certificateSha256 -ne $b.results[0].certificateSha256){throw 'Stock and KiProject certificate identities differ'}
if(!$a.results[0].v3Scheme -or !$b.results[0].v3Scheme){throw 'APK v3 signature unexpectedly absent'}
$dest=Join-Path $root 'logs\compat-lab'
$json=Join-Path $dest 'vndk30-apk-signatures.json'
$md=Join-Path $dest 'vndk30-apk-signatures.md'
$report | ConvertTo-Json -Depth 12 | Set-Content -Path $json -Encoding UTF8
$lines=@('# VNDK30 outer APK signatures (official Android SDK apksigner)', '',
  'Both stock munch and KiProject APEX packages pass apksigner verification at requested Android API 30 and 37 with APK signature scheme v3.',
  'Their signing certificate fingerprints are equal. This **does not** prove Android17 APEX manager trusts the certificate or will activate the APEX.',
  '', '| Package | API 30 | API 37 | APK v3 | Signing certificate SHA256 |',
  '|---|---|---|---|---|')
foreach($pkg in $report.packages) {
  $r30=$pkg.results[0];$r37=$pkg.results[1]
  $lines+= '| '+$pkg.label+' | '+$r30.verified+' | '+$r37.verified+' | '+$r30.v3Scheme+' | '+$r30.certificateSha256+' |'
}
$lines+=@('','## Limitations')
$lines+=@($report.caveats | ForEach-Object {'- '+$_})
$lines | Set-Content -Path $md -Encoding UTF8
Write-Output ('SIGNED_PACKAGES='+$report.packages.Count+' APK_CERT_SHA256='+$a.results[0].certificateSha256+' API30_API37_PASS=true')
