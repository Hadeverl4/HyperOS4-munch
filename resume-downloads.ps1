$ErrorActionPreference = 'Stop'
$downloads = Join-Path $PSScriptRoot 'downloads'
New-Item -ItemType Directory -Force -Path $downloads | Out-Null

$archives = @(
    @{
        Name = 'pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip'
        Bytes = 8499174063L
        MD5 = '5d79a7942cbaa8b7a9ce0ed188823286'
        Url = 'https://cdnorg.d.miui.com/OS4.0.6.0.XPCCNXM/pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip'
    },
    @{
        Name = 'munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz'
        Bytes = 6236143171L
        MD5 = '2f6342532f8800153457149a77bf82fe'
        Url = 'https://cdnorg.d.miui.com/OS1.0.15.0.ULMCNXM/munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz'
    }
)

foreach ($a in $archives) {
    $path = Join-Path $downloads $a.Name
    $size = if (Test-Path -LiteralPath $path) { (Get-Item -LiteralPath $path).Length } else { 0L }
    if ($size -gt $a.Bytes) { throw "Unexpected size in $($a.Name): $size" }
    if ($size -lt $a.Bytes) {
        Write-Host "Downloading/resuming: $($a.Name) [$size / $($a.Bytes)]"
        & curl.exe --fail --location --retry 5 --retry-delay 4 --connect-timeout 25 --continue-at - --output $path $a.Url
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $($a.Name)" }
    }
    if ((Get-Item -LiteralPath $path).Length -ne $a.Bytes) {
        throw "Incomplete archive: $($a.Name)"
    }
    Write-Host "Checking MD5: $($a.Name)"
    $actual = (Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
    if ($actual -ne $a.MD5) {
        throw "MD5 mismatch: $($a.Name) Expected $($a.MD5); actual $actual. DO NOT EXTRACT or FLASH."
    }
    Write-Host "VERIFIED: $($a.Name) (MD5 $actual)"
}
