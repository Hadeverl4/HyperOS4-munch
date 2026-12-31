<#
HyperOS4-munch M3 (Q5) - flash the de-KiProject base on munch slot a, or roll back.
DEFAULT = DRY RUN: verifies every file (SHA256 + size), prints every command, touches nothing.
-Execute writes to the phone. Run ONLY with the owner's explicit consent for that exact target (AGENTS.md section 4),
with the owner next to the phone. Never relocks, never touches modem/persist/EFS/firmware, never repartitions.

Targets (Q6 steps; procedure and budget: logs/compat-lab/m3/q5-flash-kit-report.md):
  M3Boot  Q6.2  boot chain v3 (boot, vendor_boot, dtbo, vbmeta, vbmeta_system) from the bootloader.
                Vendor/odm/upper unchanged. Needs M4 on the phone. No wipe.
  M3Base  Q6.3  boot chain v3 (again, idempotent) + vendor-q3-v2 (= v1 + AIDL boot HAL) + stock odm + system/system_ext/product v2-gl
                through fastbootd. mi_ext stays M4 v1-gl. Needs M4 on the phone. Wipe: -Wipe Erase|None.
  KiBoot  rollback of M3Boot: P0 boot chain (backup 2026-11-26) from the bootloader. Use only while vendor is Ki.
  KiM4    rollback of M3Base: Ki vendor + P0 odm + v1-gl upper through fastbootd, then P0 boot chain. Wipe: Erase|None.
  P0      full restore of the 2026-11-26 backup: bootloader 'flash super' + P0 boot chain. Wipe: Erase|None.
  M4Hal   boot HAL test on M4: vendor_a = Ki vendor + AIDL boot HAL (vendor-ki-bootctl-v1) through fastbootd.
          Needs M4 + the KiProject boot chain. No wipe. Rollback: M4Vendor.
  M4Vendor rollback of M4Hal: vendor_a = the original Ki vendor (byte-identical to the phone before M4Hal). No wipe.

-Wipe Erase = bootloader 'fastboot erase metadata' (same step as Xiaomi flash_all.bat) + 'fastboot erase userdata';
  first boot formats both (fstab flag 'formattable'). DELETES EVERYTHING ON THE PHONE incl. photos (/data/media).
  With -Execute, targets that can wipe require -Wipe to be given explicitly.

  .\tools\compat-lab\m3\flash-munch-base.ps1 -Target M3Boot                      # dry run
  .\tools\compat-lab\m3\flash-munch-base.ps1 -Target M3Boot -Execute
  .\tools\compat-lab\m3\flash-munch-base.ps1 -Target M3Base -Wipe Erase -Execute
Start state: phone in Android (USB debugging), TWRP/recovery, fastbootd or bootloader; bootloader unlocked; slot a.
#>
param(
  [ValidateSet('M3Boot', 'M3Base', 'KiBoot', 'KiM4', 'P0', 'M4Hal', 'M4Vendor')][string]$Target = 'M3Boot',
  [ValidateSet('Erase', 'None')][string]$Wipe = 'Erase',
  [switch]$Execute,
  [switch]$Yes,
  [switch]$AllowLowBattery,
  [switch]$NoReboot   # leave the phone in fastboot at the end (e.g. to enter recovery and read pstore)
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$PT = Join-Path $Root 'tools\platform-tools'
$ADB = Join-Path $PT 'adb.exe'; $FB = Join-Path $PT 'fastboot.exe'
$Log = Join-Path $Root ("logs\compat-lab\m3\q6-flash-{0}-{1}{2}.log" -f $Target, (Get-Date -Format 'yyyyMMdd-HHmmss'), $(if ($Execute) { '' } else { '-dryrun' }))

# ---- image sets (paths relative to the project root) ----
$GroupLimit = 9124708352      # qti_dynamic_partitions_a maximum, device LP metadata (lpdump of the P0 backup super)
$SuperLogical = 9125756928    # super 9,126,805,504 - first logical sector 2048 * 512
$MiExtM4 = 1139179520         # mi_ext v1-gl (M4): precondition for M3Boot / M3Base / KiM4
$BootV3 = @(
  @{ part = 'boot_a';          file = 'work\compat-lab\m3-bootlab-v3\out\boot.img';          size = 74338304; sha = '2fef618d8f40b2261280b429b42c7d83de9354c76f6224f72335069eb7e260c7' },
  @{ part = 'vendor_boot_a';   file = 'work\compat-lab\m3-bootlab-v3\out\vendor_boot.img';   size = 1433600;  sha = '952ad67d9fe9025043a92ca009e7e9a4c08454a81f2a3f9db0163ab35f8fdc8d' },
  @{ part = 'dtbo_a';          file = 'work\compat-lab\m3-bootlab-v3\out\dtbo.img';          size = 33554432; sha = '69634ba4cd8c47a7ade2ad22d70c36a173a8e2bf7e6746c0d5960765fc6e9bf0' },
  @{ part = 'vbmeta_a';        file = 'work\compat-lab\m3-bootlab-v3\out\vbmeta.img';        size = 4096;     sha = '8f70c5b73592e5797c4fedf0d847550151d18f40810222dcec0a8e3209a6be33' },
  @{ part = 'vbmeta_system_a'; file = 'work\compat-lab\m3-bootlab-v3\out\vbmeta_system.img'; size = 4096;     sha = '8f70c5b73592e5797c4fedf0d847550151d18f40810222dcec0a8e3209a6be33' })
$BootP0 = @(
  @{ part = 'boot_a';          file = 'work\m3-backup\2026-11-26\boot_a.img';          size = 201326592; sha = '7843f0b00e620c29ceba3b97d2ddccf4965fcd48b2992a1c39216effabb0365e' },
  @{ part = 'vendor_boot_a';   file = 'work\m3-backup\2026-11-26\vendor_boot_a.img';   size = 100663296; sha = '7d2790d964289940e81b211f3b46ba29f425f8f2b994084f35931efdc8df74d2' },
  @{ part = 'dtbo_a';          file = 'work\m3-backup\2026-11-26\dtbo_a.img';          size = 33554432;  sha = '4d2ec21b8ecaa17f866f46817bfbfb90213c2e35c52b585b7a7725b6eb05f0d7' },
  @{ part = 'vbmeta_a';        file = 'work\m3-backup\2026-11-26\vbmeta_a.img';        size = 131072;    sha = '832a45da3b6f0c605d72ebc8ecf8f63a26a1534bcb64a5f7fa89a50d141e68ca' },
  @{ part = 'vbmeta_system_a'; file = 'work\m3-backup\2026-11-26\vbmeta_system_a.img'; size = 131072;    sha = '832a45da3b6f0c605d72ebc8ecf8f63a26a1534bcb64a5f7fa89a50d141e68ca' })
$LogicalM3 = @(
  @{ part = 'vendor_a';     file = 'work\compat-lab\bootctl\vendor-q3-v2\out\vendor-q3-v2.img';         size = 1093296128; sha = '011ae45d336288000c5b16387389ac4a5dea47e1ca327024ce41647b7a1daca4' },   # vendor-q3-v1 + AIDL boot HAL (CP-0795)
  @{ part = 'system_a';     file = 'work\compat-lab\m3-q4\system-v2-gl\out\system-v2-gl.img';         size = 912646144;  sha = 'e91d16335345762b230cf7cb85626cde234060e20178897f977a413588fbe0f8' },
  @{ part = 'system_ext_a'; file = 'work\compat-lab\m3-q4\system_ext-v2-gl\out\system_ext-v2-gl.img'; size = 769851392;  sha = '2bfeb88c940f12810d466a9d89ce7053d8c43c97609640e2f85b36e00740a2d0' },
  @{ part = 'product_a';    file = 'work\compat-lab\m3-q4\product-v2-gl\out\product-v2-gl.img';       size = 3816583168; sha = '93fac9ef24067bbf96807ede6e885dd3dd177f1407751a7ba6daa79f858e4403' },
  @{ part = 'odm_a';        file = 'work\munch\partitions\odm_a.img';                                 size = 134217728;  sha = '04e813b1d73327cd8cc888f92485145b3a5c1bb0cfb25e0ba78d3df8c88a0653' })
$LogicalKiM4 = @(
  @{ part = 'odm_a';        file = 'work\compat-lab\m3-q5\rollback\odm_a-p0.img';             size = 57344;      sha = 'f28f9096bae91ffa2ef8c552ee12168753b8ab3d4a7c07448d662f16fd2ac326' },
  @{ part = 'system_a';     file = 'work\compat-lab\system-v1-gl\out\system.img';             size = 912646144;  sha = '14f2a5ae71c72d22f90f8fdb04ebef33c957800e3b0d23f62a426dd34c7ff3a2' },
  @{ part = 'system_ext_a'; file = 'work\compat-lab\system_ext-v1-gl\out\system_ext.img';     size = 769851392;  sha = 'd5d4cdb0d9782cfdf0d8c562a8003b1bec1233ea287e586e93e89e6e66d79e10' },
  @{ part = 'product_a';    file = 'work\compat-lab\product-v1-gl\out\product.img';           size = 3816583168; sha = '4dc5202091ae510c502f9728609b5cdd7d5cf62d9bbc0b438a56ea65b3b09fb6' },
  @{ part = 'vendor_a';     file = 'work\reference-ki\partitions\vendor_a.img';               size = 1113554944; sha = 'a9a523e72608bdb8ec451e8886eea241871e0434741423d382eaba99fdc18fdb' })
$LogicalM4Hal = @(
  @{ part = 'vendor_a';     file = 'work\compat-lab\bootctl\vendor-ki-bootctl-v1\out\vendor-ki-bootctl-v1.img'; size = 1113579520; sha = '330bd97f8add94e016add4f8f0741e434db10688663eb17d892f07aeef49c649' })
$LogicalM4Vendor = @(
  @{ part = 'vendor_a';     file = 'work\reference-ki\partitions\vendor_a.img';               size = 1113554944; sha = 'a9a523e72608bdb8ec451e8886eea241871e0434741423d382eaba99fdc18fdb' })
$SuperP0 = @{ part = 'super'; file = 'work\m3-backup\2026-11-26\super.img'; size = 9126805504; sha = '8bf0b379f946c96b3129bb653d6da01a3ef3c30a7070fd469e39dbaf36ebbaf2' }
$LogicalNames = @('system', 'system_ext', 'product', 'mi_ext', 'vendor', 'odm')
# assumed layouts, used only by the dry run (the real run reads partition-size from fastbootd)
$AssumeM4 = @{ system_a = 912646144; system_ext_a = 769851392; product_a = 3816583168; mi_ext_a = 1139179520; vendor_a = 1113554944; odm_a = 57344 }
$AssumeM4Hal = $AssumeM4.Clone(); $AssumeM4Hal.vendor_a = 1113579520   # after M4Hal (start layout of M4Vendor)
$AssumeM3 = @{ system_a = 912646144; system_ext_a = 769851392; product_a = 3816583168; mi_ext_a = 1139179520; vendor_a = 1093296128; odm_a = 134217728 }

switch ($Target) {
  'M3Boot' { $Boot = $BootV3; $Logical = @(); $Super = $null; $NeedM4 = $true; $CanWipe = $false; $Assume = $AssumeM4 }
  'M3Base' { $Boot = $BootV3; $Logical = $LogicalM3; $Super = $null; $NeedM4 = $true; $CanWipe = $true; $Assume = $AssumeM4 }
  'KiBoot' { $Boot = $BootP0; $Logical = @(); $Super = $null; $NeedM4 = $false; $CanWipe = $false; $Assume = $null }
  'KiM4'   { $Boot = $BootP0; $Logical = $LogicalKiM4; $Super = $null; $NeedM4 = $true; $CanWipe = $true; $Assume = $AssumeM3 }
  'P0'     { $Boot = $BootP0; $Logical = @(); $Super = $SuperP0; $NeedM4 = $false; $CanWipe = $true; $Assume = $null }
  'M4Hal'    { $Boot = @(); $Logical = $LogicalM4Hal; $Super = $null; $NeedM4 = $true; $CanWipe = $false; $Assume = $AssumeM4 }
  'M4Vendor' { $Boot = @(); $Logical = $LogicalM4Vendor; $Super = $null; $NeedM4 = $true; $CanWipe = $false; $Assume = $AssumeM4Hal }
}
if (-not $CanWipe) { $Wipe = 'None' }

# ---- helpers ----
function Write-Log([string]$m) {
  # never log identifiers: serial in 'devices' lines, and serialno/token/cpuid/imei-like getvar values
  $m = $m -replace '(?m)^([0-9A-Za-z]{4})[0-9A-Za-z]{4,}(\s+(device|fastboot|fastbootd|bootloader|recovery|sideload|unauthorized))', '$1****$2'
  $m = $m -replace '(?im)\b((?:serialno|serial-?number|serial|token|cpuid|cpu-id|imei\d*|meid|psn|snr|sn)\s*:\s*)\S+', '$1<masked>'
  $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $m
  Write-Host $line; Add-Content -Path $Log -Value $line -Encoding UTF8
}
function Invoke-Native([string]$exe, [string[]]$a) {
  # PS 5.1: native stderr (fastboot writes getvar answers there) must not become a terminating error
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { $txt = (& $exe @a 2>&1 | ForEach-Object { $_.ToString() }) -join "`n"; $rc = $LASTEXITCODE }
  finally { $ErrorActionPreference = $old }
  return @{ rc = $rc; text = $txt.Trim() }
}
function Invoke-Write([string]$exe, [string[]]$a) {
  # any command that changes the phone (flash, erase, reboot): printed in dry run, executed with -Execute
  $cmd = '{0} {1}' -f (Split-Path $exe -Leaf), ($a -join ' ')
  if (-not $Execute) { Write-Log "DRY-RUN would run: $cmd"; return }
  Write-Log "RUN: $cmd"
  $r = Invoke-Native $exe $a
  Write-Log $r.text
  if ($r.rc -ne 0) { throw "FAILED (exit $($r.rc)): $cmd" }
}
function Get-FbVar([string]$name) {
  $r = Invoke-Native $FB @('getvar', $name)
  $m = [regex]::Match($r.text, '(?m)^(?:\(bootloader\)\s*)?' + [regex]::Escape($name) + ':\s*(.*)$')
  if ($m.Success) { return $m.Groups[1].Value.Trim() } else { return '' }
}
function Get-Mode {
  $st = (Invoke-Native $ADB @('get-state')).text
  if ($st -match '^(device|recovery|sideload)$') { return $(if ($st -eq 'device') { 'android' } else { 'recovery' }) }
  $d = (Invoke-Native $FB @('devices')).text
  if ($d -match '\S+\s+(fastboot|fastbootd)') { if ((Get-FbVar 'is-userspace') -eq 'yes') { return 'fastbootd' } else { return 'bootloader' } }
  return 'none'
}
$script:Mode = 'none'
$script:MiExtAndroid = [int64]0
function Enter-Mode([string]$want) {
  if (-not $Execute) {
    if ($script:Mode -ne $want) { Write-Log "DRY-RUN would reboot to $want and wait (from '$($script:Mode)')"; $script:Mode = $want }
    return
  }
  $cur = Get-Mode
  if ($cur -eq $want) { $script:Mode = $want; return }
  switch ($cur) {
    'android'    { Invoke-Write $ADB @('reboot', $(if ($want -eq 'fastbootd') { 'fastboot' } else { 'bootloader' })) }
    'recovery'   { Invoke-Write $ADB @('reboot', $(if ($want -eq 'fastbootd') { 'fastboot' } else { 'bootloader' })) }
    'fastbootd'  { Invoke-Write $FB @('reboot', 'bootloader') }
    'bootloader' {
      try { Invoke-Write $FB @('reboot', 'fastboot') }
      catch { throw "bootloader could not reboot to fastbootd ($_). Boot Android or recovery and rerun the same target: every step is idempotent." }
    }
    default      { throw "no device connected (wanted $want)" }
  }
  for ($i = 0; $i -lt 240; $i += 3) {
    Start-Sleep 3
    $m = Get-Mode
    if ($m -eq $want) { $script:Mode = $want; Write-Log "now in $want"; return }
  }
  throw "timeout waiting for $want (last mode '$m'). Bootloader is always reachable with Power+Vol-down."
}
$script:LoggedAll = @{}
function Test-Common([string]$mode) {
  if (-not $Execute) { Write-Log "DRY-RUN would check in ${mode}: product munch, current-slot a$(if ($mode -eq 'bootloader') { ', unlocked yes' } else { ', is-userspace yes' }); log 'getvar all' (masked)"; return }
  $prod = Get-FbVar 'product'
  if ($prod -ne 'munch') { throw "fastboot product is '$prod', not munch" }
  $slot = Get-FbVar 'current-slot'
  if ($slot -notmatch '^_?a$') { throw "current slot is '$slot', not a" }
  if ($mode -eq 'bootloader') {
    $u = Get-FbVar 'unlocked'
    if ($u -ne 'yes') { throw "bootloader reports unlocked='$u'; STOP (never flash a locked bootloader)" }
  } elseif ((Get-FbVar 'is-userspace') -ne 'yes') { throw 'not in fastbootd' }
  if (-not $script:LoggedAll[$mode]) {
    $all = Invoke-Native $FB @('getvar', 'all')
    Write-Log "getvar all ($mode):`n$($all.text)"
    $script:LoggedAll[$mode] = $true
  }
  Write-Log "OK $mode product=munch slot=a"
}
function Get-Layout {
  # read the logical partition sizes from fastbootd; absent partition -> 0
  $lay = @{}
  foreach ($n in $LogicalNames) {
    foreach ($s in @('_a', '_b')) {
      $v = Get-FbVar ("partition-size:$n$s")
      $lay["$n$s"] = $(if ($v -match '^0x([0-9A-Fa-f]+)$') { [Convert]::ToInt64($Matches[1], 16) } elseif ($v -match '^\d+$') { [int64]$v } else { [int64]0 })
      if ("$n$s" -eq 'mi_ext_a' -and $v -eq '' -and $script:MiExtAndroid -gt 0) {
        Write-Log ('partition-size:mi_ext_a not reported by this fastbootd; using the Android df value {0:N0} B' -f $script:MiExtAndroid)
        $lay['mi_ext_a'] = $script:MiExtAndroid
      }
    }
  }
  return $lay
}
function Test-Layout($lay, [string]$what) {
  $a = [int64]0; $b = [int64]0
  foreach ($n in $LogicalNames) { $a += $lay["${n}_a"]; $b += $lay["${n}_b"] }
  Write-Log ("layout ($what): " + (($LogicalNames | ForEach-Object { '{0}_a={1:N0}' -f $_, $lay["${_}_a"] }) -join ' ') + ('  sum_a={0:N0} sum_b={1:N0}' -f $a, $b))
  if ($NeedM4 -and $lay['mi_ext_a'] -ne $MiExtM4) {
    throw ("mi_ext_a is {0:N0} B, expected {1:N0} (M4 v1-gl). Flash M4 first: tools\compat-lab\m4\flash-m4.ps1 -Set M4" -f $lay['mi_ext_a'], $MiExtM4)
  }
  $peak = [int64]0
  foreach ($n in $LogicalNames) {
    $cur = $lay["${n}_a"]; $f = $Logical | Where-Object { $_.part -eq "${n}_a" }
    $peak += $(if ($f -and $f.size -gt $cur) { [int64]$f.size } else { $cur })
  }
  Write-Log ('budget: group limit {0:N0}; peak during this target {1:N0} (free {2:N0}); with _b {3:N0} of {4:N0}' -f $GroupLimit, $peak, ($GroupLimit - $peak), ($peak + $b), $SuperLogical)
  if ($peak -gt $GroupLimit -or ($peak + $b) -gt $SuperLogical) { throw 'super budget exceeded; STOP before writing anything' }
}

# any stop is written to the log too (the owner can send the log as is: identifiers are masked)
trap { Write-Log "STOPPED: $_"; break }

# ---- 0. banner, files ----
Write-Log "=== flash-munch-base.ps1 Target=$Target Execute=$Execute Wipe=$Wipe ==="
$files = @($Boot) + @($Logical); if ($Super) { $files += $Super }
foreach ($f in $files) {
  $p = Join-Path $Root $f.file
  if (-not (Test-Path $p)) { throw "missing $($f.file)" }
  $len = (Get-Item $p).Length
  if ($len -ne $f.size) { throw "size mismatch $($f.file): $len != $($f.size)" }
  $h = (Get-FileHash $p -Algorithm SHA256).Hash.ToLower()
  if ($h -ne $f.sha) { throw "SHA256 mismatch $($f.file): $h" }
  Write-Log ('OK sha256+size {0} -> {1} ({2:N0} B)' -f $f.file, $f.part, $len)
}
if ($Execute -and $CanWipe -and -not $PSBoundParameters.ContainsKey('Wipe')) {
  throw "Target $Target needs an explicit choice: -Wipe Erase (deletes ALL data incl. photos) or -Wipe None"
}
if ($Wipe -eq 'Erase') { Write-Log 'WARNING: -Wipe Erase deletes ALL user data on the phone, including photos and files (/data/media). Back them up first.' }
if ($Target -eq 'KiBoot') { Write-Log 'NOTE: KiBoot only restores the boot chain. If vendor is already vendor-q3 (after M3Base), use -Target KiM4 instead.' }

# ---- 1. device ----
$script:Mode = Get-Mode
Write-Log "device mode: $($script:Mode)"
if ($script:Mode -eq 'none') { if ($Execute) { throw 'no device connected' } else { Write-Log 'DRY-RUN: no device connected (ok for a dry run)' } }
if ($script:Mode -eq 'android') {
  $r = Invoke-Native $ADB @('shell', 'getprop ro.product.device; uname -r; dumpsys battery | grep level:; df -k /mi_ext | tail -n 1')
  $lines = $r.text -split "`n"
  if ($lines.Count -lt 3) { throw "could not read device info over adb: $($r.text)" }
  # TWRP fastbootd (Ki kernel baseband_guard) does not report partition-size:mi_ext_a (seen 2026-12-07);
  # the mounted mi_ext filesystem size from Android is used as the fallback for the M4 check
  # (grep level: also matches 'Capacity level:', so find the df line by its mount point, not by index)
  $dfLine = $lines | Where-Object { $_.Trim() -match '\s/mi_ext$' } | Select-Object -First 1
  if ($dfLine) {
    $df = ($dfLine.Trim() -split '\s+')
    if ($df.Count -ge 6 -and $df[1] -match '^\d+$') { $script:MiExtAndroid = [int64]$df[1] * 1024 }
  }
  Write-Log ('mi_ext filesystem size (Android df): {0:N0} B' -f $script:MiExtAndroid)
  if ($lines[0].Trim() -ne 'munch') { throw "device is '$($lines[0])', not munch" }
  Write-Log "kernel: $($lines[1].Trim())  ($(if ($lines[1] -match 'cip136-st20-perf') { 'kernel v6 = boot chain v3' } elseif ($lines[1] -match 'Ki-kernel') { 'KiProject boot chain' } else { 'unknown boot chain' }))"
  if ($Target -in @('M4Hal', 'M4Vendor') -and $lines[1] -notmatch 'Ki-kernel') { throw "$Target is for the KiProject boot chain (M4); kernel is '$($lines[1].Trim())'" }
  $lvl = [int]($lines[2] -replace '\D', '')
  Write-Log "battery $lvl%"
  if ($lvl -lt 60 -and -not $AllowLowBattery) { throw "battery $lvl% < 60% (charge first or pass -AllowLowBattery)" }
}
if ($Execute -and -not $Yes) {
  $ans = Read-Host "About to WRITE target '$Target' (wipe: $Wipe) to the phone. Type the target name to continue"
  if ($ans -ne $Target) { throw 'not confirmed; nothing written' }
}

# ---- 2. layout + budget check in fastbootd (targets that depend on what is in super) ----
if ($NeedM4) {
  Enter-Mode 'fastbootd'
  Test-Common 'fastbootd'
  if ($Execute) { Test-Layout (Get-Layout) 'before' }
  else { Write-Log 'DRY-RUN layout check uses the assumed start layout:'; Test-Layout $Assume 'assumed' }
}

# ---- 3. order of work per target ----
function Write-BootChain {
  Enter-Mode 'bootloader'; Test-Common 'bootloader'
  foreach ($f in $Boot) { Invoke-Write $FB @('flash', $f.part, (Join-Path $Root $f.file)) }
}
function Write-Logical {
  Enter-Mode 'fastbootd'; Test-Common 'fastbootd'
  $lay = $(if ($Execute) { Get-Layout } else { $Assume })
  if ($Execute) { Test-Layout $lay 'before logical writes' }
  # shrinking partitions first, growing ones last (each step stays under the peak checked above)
  $ordered = $Logical | Sort-Object { [int64]$_.size - [int64]$lay[$_.part] }
  foreach ($f in $ordered) { Invoke-Write $FB @('flash', $f.part, (Join-Path $Root $f.file)) }
  if ($Execute) {
    $after = Get-Layout
    foreach ($f in $Logical) { if ($after[$f.part] -ne $f.size) { throw ('{0} is {1:N0} B after flash, expected {2:N0}' -f $f.part, $after[$f.part], $f.size) } }
    Test-Layout $after 'after logical writes'
  }
}
function Invoke-Wipe {
  if ($Wipe -ne 'Erase') { Write-Log 'Wipe None: user data kept (vendor/keystore change may need a wipe; see report)'; return }
  Enter-Mode 'bootloader'; Test-Common 'bootloader'
  Invoke-Write $FB @('erase', 'metadata')
  Invoke-Write $FB @('erase', 'userdata')
}
switch ($Target) {
  'M3Boot' { Write-BootChain }
  'KiBoot' { Write-BootChain }
  'M3Base' { Write-BootChain; Write-Logical; Invoke-Wipe }        # kernel v6 first: vendor-q3 needs it; fastbootd then runs on kernel v6
  'KiM4'   { Write-Logical; Write-BootChain; Invoke-Wipe }        # logical first while the M3 recovery/fastbootd is still installed
  'M4Hal'    { Write-Logical }                                     # vendor_a only; boot chain, data untouched
  'M4Vendor' { Write-Logical }
  'P0'     { Enter-Mode 'bootloader'; Test-Common 'bootloader'
             Invoke-Write $FB @('flash', 'super', (Join-Path $Root $Super.file))
             Write-BootChain; Invoke-Wipe }
}
if ($NoReboot) { Write-Log 'NoReboot: phone left in fastboot mode' }
elseif ($script:Mode -in @('bootloader', 'fastbootd')) { Invoke-Write $FB @('reboot') }
Write-Log "=== done ($Target, Execute=$Execute, Wipe=$Wipe).$(if ($Wipe -eq 'Erase') { ' First boot after a wipe can take several minutes.' }) Log: $Log ==="
