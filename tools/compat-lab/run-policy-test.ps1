# Offline policy linking wrapper. No ROM image, phone, or source file is modified.
[CmdletBinding()]
param(
  [string]$DockerImage = 'hyperos4-secilc-modern:local',
  [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$RunLabel = 'modern',
  [ValidateSet('china','reference')][string]$VendorVariant = 'china',
  [ValidateSet('kiproject','stock')][string]$MappingVariant = 'kiproject',
  [ValidateSet('donor','stock')][string]$PlatformVariant = 'donor'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
$inputs = @(
  @{source='logs\vintf\unpacked\pudding-system'; target='/src/donor_system'},
  @{source='logs\vintf\unpacked\pudding-system_ext'; target='/src/donor_ext'},
  @{source='logs\vintf\unpacked\pudding-product'; target='/src/donor_product'},
  @{source='logs\vintf\unpacked\munch-vendor'; target='/src/target_vendor'},
  @{source='logs\reference-ki\unpacked\ki-system'; target='/src/ref_system'},
  @{source='logs\reference-ki\unpacked\ki-system_ext'; target='/src/ref_ext'},
  @{source='logs\reference-ki\unpacked\ki-product'; target='/src/ref_prod'},
  @{source='logs\reference-ki\unpacked\ki-vendor'; target='/src/ref_vendor'},
  @{source='logs\vintf\unpacked\munch-system'; target='/src/stock_system'},
  @{source='logs\vintf\unpacked\munch-system_ext'; target='/src/stock_ext'},
  @{source='logs\vintf\unpacked\munch-product'; target='/src/stock_product'},
  @{source='tools\compat-lab'; target='/scripts'}
)
$mountArgs = New-Object System.Collections.Generic.List[string]
foreach ($entry in $inputs) {
   $full = Join-Path $root $entry.source
   if (!(Test-Path -LiteralPath $full -PathType Container)) { throw "Missing source: $full" }
   $mountArgs.Add('--mount')
   $mountArgs.Add(('type=bind,source=' + $full + ',target=' + $entry.target + ',readonly'))
}
$outputDir = Join-Path $root ('logs\compat-lab\' + $RunLabel)
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
$mountArgs.Add('--mount')
$mountArgs.Add(('type=bind,source=' + $outputDir + ',target=/out'))
$argsForDocker = @('run','--rm','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges','--read-only','--tmpfs','/tmp:rw,size=256m','--env',('VENDOR_VARIANT=' + $VendorVariant),'--env',('MAPPING_VARIANT=' + $MappingVariant),'--env',('PLATFORM_VARIANT=' + $PlatformVariant)) + @($mountArgs.ToArray()) + @($DockerImage,'bash','/scripts/compile-selinux.sh')
Write-Output 'SELinux host-only compatibility analysis; source mounts read-only, no network, no device access.'
& docker.exe @argsForDocker 2>&1 | Tee-Object -FilePath (Join-Path $outputDir 'secilc-run.log')
$rc = $LASTEXITCODE
Write-Output ("Docker exit code: " + $rc)
if ($rc -ne 0) { exit $rc }
