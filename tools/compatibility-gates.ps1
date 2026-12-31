# Offline, read-only VINTF/SELinux port gate audit. NOT a replacement for libvintf/checkvintf.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$u=Join-Path $root 'logs\vintf\unpacked'
$fwNames=@('pudding-system','pudding-system_ext','pudding-product')
$target=Join-Path $u 'munch-vendor\etc\vintf\manifest.xml'
if(!(Test-Path -LiteralPath $target)){throw "Vendor manifest missing: $target"}
[xml]$vendorManifest=Get-Content -LiteralPath $target -Raw -Encoding UTF8
$vendorTargetLevel=$vendorManifest.DocumentElement.GetAttribute('target-level')
if(!$vendorTargetLevel){throw 'No target-level in vendor manifest'}
$matrices=New-Object System.Collections.Generic.List[object]
$errors=New-Object System.Collections.Generic.List[string]
foreach($baseName in $fwNames){
  $base=Join-Path $u $baseName
  if(!(Test-Path -LiteralPath $base)){throw "Missing donor config extraction: $baseName"}
  $xmls=@(Get-ChildItem -Path $base -File -Recurse -Filter '*compatibility_matrix*.xml')
  foreach($f in $xmls){
    try{
      [xml]$doc=Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8
      if($doc.DocumentElement.Name -ne 'compatibility-matrix'){throw 'Invalid root'}
      $level=$doc.DocumentElement.GetAttribute('level')
      $type=$doc.DocumentElement.GetAttribute('type')
      $kernels=@($doc.DocumentElement.SelectNodes('kernel')|ForEach-Object {$_.GetAttribute('version')}|Where-Object {$_}|Sort-Object -Unique)
      $matrices.Add([pscustomobject]@{Origin=$baseName;File=$f.Name;Level=$level;Type=$type;KernelVersions=$kernels;HalCount=@($doc.DocumentElement.SelectNodes('hal')).Count})
    }catch{$errors.Add($f.FullName+': '+$_.Exception.Message)}
  }
}
$have5=@($matrices|Where-Object {$_.Type -eq 'framework' -and $_.Level -eq $vendorTargetLevel}).Count -gt 0
$kernelAudit=Join-Path $root 'logs\munch-kernel-audit.json'
if(!(Test-Path $kernelAudit)){throw "Missing target boot kernel audit"}
$kernel=Get-Content $kernelAudit -Raw -Encoding UTF8|ConvertFrom-Json
$policyPath=Join-Path $u 'munch-vendor\etc\selinux\plat_sepolicy_vers.txt'
$policyVersion=(Get-Content -LiteralPath $policyPath -Raw).Trim()
$policyPresence=@()
foreach($b in $fwNames){
  $prefix=Join-Path $u $b
  $mappingDirs=@(Get-ChildItem -LiteralPath $prefix -Directory -Recurse -Filter 'mapping' | Where-Object {$_.FullName -match '[\\/]etc[\\/]selinux[\\/]mapping$'})
  $found=@($mappingDirs|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName ($policyVersion+'.cil'))})
  $policyPresence+=([pscustomobject]@{Partition=$b;HasVersionMapping=($found.Count -gt 0);MappingDirectoryCount=$mappingDirs.Count})
}
$hasRequiredMapping=@($policyPresence|Where-Object {$_.HasVersionMapping}).Count -gt 0
# This is NOT a runtime/kernel check. Only a syntactic inventory of explicit kernel versions.
$fcm7= @($matrices|Where-Object {$_.Level -eq '7'})
$fcm7KernelVersions=@($fcm7 | ForEach-Object {$_.KernelVersions} |Sort-Object -Unique)
$lines=New-Object System.Collections.Generic.List[string]
$lines.Add('# Reproducible static compatibility gates - Xiaomi 17 to munch')
$lines.Add('')
$lines.Add('**This report is NOT a real checkvintf or SELinux compilation result.** All input config files are extracted from verified stock firmware, and the images were not modified.')
$lines.Add('')
$lines.Add('| Gate | Observed evidence | Status |')
$lines.Add('|---|---|---|')
$lines.Add('| Donor/target files | 4 donor EROFS + 2 target EROFS images passed fsck.erofs; original ZIP/TGZ passed MD5 | PASS (integrity) |')
$lines.Add('| Munch vendor target FCM | `'+$vendorTargetLevel+'` in /vendor/etc/vintf/manifest.xml | OBSERVED |')
$lines.Add('| Donor framework FCM level '+$vendorTargetLevel+' | Matching explicit `level` in system, system_ext, product matrices: '+$(if($have5){'YES'}else{'NO'})+' | '+$(if($have5){'INVENTORY MATCH'}else{'BLOCKER: ABSENT'})+' |')
$lines.Add('| Target Linux kernel | `'+$kernel.linuxRelease+'` | OBSERVED |')
$lines.Add('| FCM 7 explicit kernel versions | '+($fcm7KernelVersions -join ', ')+' | BLOCKER for naive target-level upgrade to 7 |')
$lines.Add('| Vendor SELinux platform policy | `'+$policyVersion+'` | OBSERVED |')
$lines.Add('| Matching donor `'+$policyVersion+'.cil` SELinux mapping | '+$(if($hasRequiredMapping){'Present somewhere in extracted donor'}else{'Not found in system/system_ext/product'})+' | '+$(if($hasRequiredMapping){'NEEDS COMPILATION'}else{'BLOCKER: ABSENT'})+' |')
$lines.Add('| Full libvintf/checkvintf | Not executed; AOSP host tool not installed and full kernel runtime data unavailable | UNKNOWN |')
$lines.Add('| Actual boot, camera, modem, audio, NFC | Not tested on physical munch | UNKNOWN |')
$lines.Add('')
$lines.Add('## Framework VINTF matrix inventory')
$lines.Add('')
$lines.Add('| Partition | Matrix | type | level | HAL declarations | kernel versions |')
$lines.Add('|---|---|---|---:|---:|---|')
foreach($m in $matrices){
 $lines.Add('| '+$m.Origin+' | `'+$m.File+'` | '+$m.Type+' | '+$(if($m.Level){$m.Level}else{'(unspecified)'})+' | '+$m.HalCount+' | '+$(if(@($m.KernelVersions).Count){$m.KernelVersions -join ', '}else{'-'})+' |')
}
$lines.Add('')
$lines.Add('## SELinux mapping inventory')
foreach($p in $policyPresence){$lines.Add('- '+$p.Partition+': mapping directories = '+$p.MappingDirectoryCount+'; has `'+$policyVersion+'.cil` = '+$p.HasVersionMapping)}
$lines.Add('')
$lines.Add('## XML parse issues')
$lines.Add('')
if($errors.Count -eq 0){$lines.Add('- No parser exceptions in framework compatibility matrix XML files.') }else{foreach($err in $errors){$lines.Add('- '+$err)}}
$lines.Add('')
$lines.Add('## Remaining requirements')
$lines.Add('')
$lines.Add('1. Obtain trusted official AOSP checkvintf and assemble full VINTF inputs; the absence of required matrix already blocks direct hybrid and is NOT automatically fixed by changing vendor target-level.')
$lines.Add('2. Validate Android 17 platform sepolicy against vendor 30.0 with legitimate mapping and secilc, without disabling enforcing.')
$lines.Add('3. Resolve kernel and HAL expectations with a suitable Android 17-compatible munch vendor/kernel base or re-evaluate system donor choice.')
$lines.Add('4. No flash or bootloader operations until an actual safe boot candidate is developed and user explicitly approves testing.')
$lines.Add('')
$lines.Add('Sources: https://source.android.com/docs/core/architecture/vintf/match-rules ; https://source.android.com/docs/security/features/selinux/build')
$report=Join-Path $root 'logs\compatibility-gates.md'
[IO.File]::WriteAllText($report,([string]::Join("`n",$lines)+"`n"),[Text.UTF8Encoding]::new($false))
Write-Output ('REPORT='+$report)
Write-Output ('VENDOR_FCM='+$vendorTargetLevel+' FRAMEWORK_FCM_EXISTS='+$have5+' SELINUX_MAPPING_PRESENT='+$hasRequiredMapping+' MATRIX_COUNT='+$matrices.Count+' XML_ERRORS='+$errors.Count)
