<#
HyperOS4-munch M4 — flash the v1-gl set (or roll back to M2.8) on munch, slot a.
DEFAULT = DRY RUN: verifies files and prints every command; touches nothing.
-Execute actually writes to the phone. Run ONLY with the owner's explicit consent (AGENTS.md section 4),
with the owner next to the phone. Wipes app data (twrp wipe data keeps /data/media). Never relocks.

  .\tools\compat-lab\m4\flash-m4.ps1                     # dry run, M4 set
  .\tools\compat-lab\m4\flash-m4.ps1 -Execute            # flash M4 v1-gl
  .\tools\compat-lab\m4\flash-m4.ps1 -Set M28 -Execute   # rollback to M2.8
Start state: phone booted to Android (USB debugging) or in TWRP; bootloader unlocked; TWRP 3.7.1_12 on recovery.
Procedure source: logs/compat-lab/m4/p5-super-budget-and-flash-plan.md
#>
param(
  [ValidateSet('M4', 'M28')][string]$Set = 'M4',
  [switch]$Execute,
  [switch]$AllowLowBattery,
  [switch]$SkipWipe
)
$ErrorActionPreference = 'Stop'
$Root = Resolve-Path (Join-Path $PSScriptRoot '..\..\..')
$PT = Join-Path $Root 'tools\platform-tools'
$ADB = Join-Path $PT 'adb.exe'; $FB = Join-Path $PT 'fastboot.exe'
$W = Join-Path $Root 'work\compat-lab'
$Log = Join-Path $Root ("logs\compat-lab\m4\p6-flash-{0}-{1}.log" -f $Set, (Get-Date -Format 'yyyyMMdd-HHmmss'))

$Sets = @{
  M4  = @{
    fastboot = @(
      @{ part = 'system';     file = 'system-v1-gl\out\system.img';         sha = '14f2a5ae71c72d22f90f8fdb04ebef33c957800e3b0d23f62a426dd34c7ff3a2' },
      @{ part = 'system_ext'; file = 'system_ext-v1-gl\out\system_ext.img'; sha = 'd5d4cdb0d9782cfdf0d8c562a8003b1bec1233ea287e586e93e89e6e66d79e10' },
      @{ part = 'product';    file = 'product-v1-gl\out\product.img';       sha = '4dc5202091ae510c502f9728609b5cdd7d5cf62d9bbc0b438a56ea65b3b09fb6' })
    miext = @{ file = 'mi_ext-v1-gl\mi_ext_v1_gl.zip'; sha = 'd53bc698d9a3902f0347c66a5ede9950a2ab5a8bcd086a734c6462618a7a6fe2'; size = 1139179520 }
  }
  M28 = @{
    fastboot = @(
      @{ part = 'system';     file = 'system-v2\out\system.img';         sha = '94a2fadd9e65073f04c224ed0becfe8d11272d6eee9425f1639de133f973317c' },
      @{ part = 'system_ext'; file = 'system_ext-v8\out\system_ext.img'; sha = '085a823c5021703e9da9310b37cf3eca8a92541f30664f14aeaba70871462981' },
      @{ part = 'product';    file = 'product-v18\out\product.img';      sha = '09283baad0aa4eb17650e0b9272658d27b2b86e465f41f73b62d49e2db97a91e' })
    miext = @{ file = 'mi_ext-v4\mi_ext_v4.zip'; sha = '009d8ef64ad4c5f5e0d8c5afe15e8dc6a558e6f0a96433d005fdce9f443b8b32'; size = 168828928 }
  }
}
$S = $Sets[$Set]

function Write-Log([string]$m) {
  # mask anything that looks like a device serial (8+ hex/alnum token at line start or after 'serialno:')
  $m = $m -replace '(?m)^([0-9A-Za-z]{4})[0-9A-Za-z]{4,}(\s+(device|fastboot|recovery|sideload|unauthorized))', '$1****$2'
  $m = $m -replace '(serialno:\s*)\S+', '$1<masked>'
  $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $m
  Write-Host $line; Add-Content -Path $Log -Value $line -Encoding UTF8
}
function Get-Native([string]$exe, [string[]]$a) {
  # PS 5.1: native stderr becomes an ErrorRecord under EAP=Stop; read output without throwing
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { return (& $exe @a 2>$null | Out-String).Trim() } finally { $ErrorActionPreference = $old }
}
function Invoke-Tool([string]$exe, [string[]]$a, [switch]$Write) {
  $cmd = '{0} {1}' -f (Split-Path $exe -Leaf), ($a -join ' ')
  if ($Write -and -not $Execute) { Write-Log "DRY-RUN would run: $cmd"; return '' }
  Write-Log "RUN: $cmd"
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { $out = & $exe @a 2>&1 | Out-String; $rc = $LASTEXITCODE } finally { $ErrorActionPreference = $old }
  Write-Log ($out.Trim())
  if ($rc -ne 0) { throw "FAILED (exit $rc): $cmd" }
  return $out
}
function Wait-State([string]$want, [int]$sec = 180) {
  if (-not $Execute) { Write-Log "DRY-RUN would wait for $want"; return }
  for ($i = 0; $i -lt $sec; $i += 3) {
    if ($want -eq 'fastboot') { $d = Get-Native $FB @('devices'); if ($d -match 'fastboot') { return } }
    else { $st = Get-Native $ADB @('get-state'); if ($st -eq $want) { return } }
    Start-Sleep 3
  }
  throw "timeout waiting for $want"
}

Write-Log "=== flash-m4.ps1 Set=$Set Execute=$Execute SkipWipe=$SkipWipe ==="
# 0. files
foreach ($f in @($S.fastboot + $S.miext)) {
  $p = Join-Path $W $f.file
  if (-not (Test-Path $p)) { throw "missing $p" }
  $h = (Get-FileHash $p -Algorithm SHA256).Hash.ToLower()
  if ($h -ne $f.sha) { throw "SHA256 mismatch $($f.file): $h" }
  Write-Log "OK sha256 $($f.file)"
}
# 1. device
$state = Get-Native $ADB @('get-state')
$fbdev = Get-Native $FB @('devices')
Write-Log "adb state: '$state'  fastboot: '$fbdev'"
if (-not $state -and -not $fbdev) { if ($Execute) { throw 'no device connected' } else { Write-Log 'DRY-RUN: no device connected (ok for dry run)' } }
if ($state -eq 'device') {
  $prod = Get-Native $ADB @('shell', 'getprop', 'ro.product.device')
  if ($prod -ne 'munch') { throw "device is '$prod', not munch" }
  $lvl = [int](((Get-Native $ADB @('shell', 'dumpsys', 'battery')) -split "`n" | Select-String 'level:' | Select-Object -First 1) -replace '\D', '')
  Write-Log "battery $lvl%"
  if ($lvl -lt 60 -and -not $AllowLowBattery) { throw "battery $lvl% < 60% (charge first or pass -AllowLowBattery)" }
  Invoke-Tool $ADB @('reboot', 'fastboot') -Write | Out-Null
} elseif ($state -eq 'recovery') {
  Invoke-Tool $ADB @('reboot', 'fastboot') -Write | Out-Null
}
Wait-State 'fastboot'
# 2. fastbootd sanity
if ($Execute) {
  $u = Invoke-Tool $FB @('getvar', 'is-userspace')
  if ($u -notmatch 'is-userspace:\s*yes') { throw 'not in fastbootd (userspace)' }
  $slot = Invoke-Tool $FB @('getvar', 'current-slot')
  if ($slot -notmatch 'current-slot:\s*a') { throw 'current slot is not a' }
  Invoke-Tool $FB @('getvar', 'all') | Out-Null   # logged (serial masked) for the super budget record
}
# 3. logical partitions via fastbootd
foreach ($f in $S.fastboot) { Invoke-Tool $FB @('flash', $f.part, (Join-Path $W $f.file)) -Write | Out-Null }
Invoke-Tool $FB @('resize-logical-partition', 'mi_ext_a', [string]$S.miext.size) -Write | Out-Null
# 4. mi_ext via TWRP zip (fastbootd of TWRP cannot write mi_ext_a)
Invoke-Tool $FB @('reboot', 'recovery') -Write | Out-Null
Wait-State 'recovery' 240
Invoke-Tool $ADB @('push', (Join-Path $W $S.miext.file), '/tmp/miext.zip') -Write | Out-Null
$o = Invoke-Tool $ADB @('shell', 'twrp', 'install', '/tmp/miext.zip') -Write
if ($Execute -and $o -notmatch 'mi_ext_a OK sha256 verified') { throw 'mi_ext zip did not verify; STOP (phone left in TWRP)' }
# 5. wipe + APEX state
if (-not $SkipWipe) {
  Invoke-Tool $ADB @('shell', 'twrp', 'wipe', 'data') -Write | Out-Null
  Invoke-Tool $ADB @('shell', 'mount /metadata 2>/dev/null; rm -rf /metadata/apex; ls /metadata') -Write | Out-Null
} else { Write-Log 'SkipWipe: data NOT wiped (CN<->Global switch normally needs a wipe)' }
Invoke-Tool $ADB @('reboot') -Write | Out-Null
Write-Log "=== done ($Set). First boot can take several minutes. Log: $Log ==="
