$ErrorActionPreference='Stop'
$archives = @(
    @{ Name='pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip'; Bytes=8499174063L; MD5='5d79a7942cbaa8b7a9ce0ed188823286' },
    @{ Name='munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz'; Bytes=6236143171L; MD5='2f6342532f8800153457149a77bf82fe' }
)
$invalid=0
foreach($a in $archives) {
    $path=Join-Path (Join-Path $PSScriptRoot 'downloads') $a.Name
    if(!(Test-Path -LiteralPath $path)) { Write-Warning "MISSING: $($a.Name)"; $invalid++; continue }
    $size=(Get-Item -LiteralPath $path).Length
    if($size -ne $a.Bytes) { Write-Warning "INCOMPLETE: $($a.Name) [$size/$($a.Bytes)]";$invalid++;continue }
    $hash=(Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
    if($hash -ne $a.MD5) { Write-Warning "MD5 MISMATCH: $($a.Name), actual=$hash, expected=$($a.MD5)";$invalid++ }
    else { Write-Host "VERIFIED: $($a.Name) ($hash)" }
}
if($invalid -gt 0) { exit 1 }
