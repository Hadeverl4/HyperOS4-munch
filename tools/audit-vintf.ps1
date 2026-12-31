$ErrorActionPreference='Stop'
$root = Split-Path -Parent $PSScriptRoot
$base = Join-Path $root 'logs\vintf\unpacked'
$fw = Join-Path $base 'pudding-system\system'
$vendor = Join-Path $base 'munch-vendor'
$odm = Join-Path $base 'munch-odm'
function Prop([string]$file,[string]$key) {
    if(!(Test-Path -LiteralPath $file)){return 'NOT EXTRACTED'}
    $escaped=[regex]::Escape($key)
    $text=[IO.File]::ReadAllText($file)
    $match=[regex]::Match($text,"(?m)^$escaped=(.*)$")
    if($match.Success){return $match.Groups[1].Value.Trim()}
    return 'NOT DECLARED'
}
$manifestPath=Join-Path $vendor 'etc\vintf\manifest.xml'
$matrixPath=Join-Path $fw 'etc\vintf'
$manifest=[xml](Get-Content $manifestPath -Raw -Encoding UTF8)
$target=$manifest.DocumentElement.GetAttribute('target-level')
$matrices=Get-ChildItem -LiteralPath $matrixPath -Filter 'compatibility_matrix*.xml' -File | ForEach-Object {
    $doc=[xml](Get-Content $_.FullName -Raw -Encoding UTF8)
    [pscustomobject]@{ File=$_.Name; Level=$doc.DocumentElement.GetAttribute('level'); HalCount=@($doc.SelectNodes('/compatibility-matrix/hal')).Count }
}
$vendorHalFiles=Get-ChildItem (Join-Path $vendor 'etc\vintf') -Filter '*.xml' -File -Recurse | Where-Object { $_.Name -ne 'compatibility_matrix.xml' }
$halNames=New-Object System.Collections.Generic.List[string]
foreach($entry in $vendorHalFiles){
  try{
    $doc=[xml](Get-Content $entry.FullName -Raw -Encoding UTF8)
    if($doc.DocumentElement.Name -ne 'manifest'){continue}
    foreach($hal in $doc.SelectNodes('/manifest/hal')){
      $n=$hal.SelectSingleNode('name')
      if($null -ne $n){$halNames.Add($n.InnerText)}
    }
  } catch { Write-Warning ('Could not parse XML '+$entry.Name+': '+$_.Exception.Message) }
}
$names=@($halNames | Sort-Object -Unique)
$donorProp=Join-Path $fw 'build.prop'
$vendorProp=Join-Path $vendor 'build.prop'
$sepolicyPath=Join-Path $vendor 'etc\selinux\plat_sepolicy_vers.txt'
$sepolicy=if(Test-Path $sepolicyPath){(Get-Content $sepolicyPath -Raw).Trim()}else{'NOT FOUND'}
$md=New-Object System.Collections.Generic.List[string]
$md.Add('# Preliminary VINTF/SELinux compatibility audit')
$md.Add('')
$md.Add('Status: **BLOCKED / STATIC ANALYSIS ONLY**. This is NOT a complete libvintf check.')
$md.Add('')
$md.Add('## Firmware properties')
$md.Add('')
$md.Add('| Item | Observed value |')
$md.Add('|---|---|')
$md.Add('| Donor framework SDK | '+(Prop $donorProp 'ro.build.version.sdk')+' |')
$md.Add('| Donor Android release | '+(Prop $donorProp 'ro.build.version.release')+' |')
$md.Add('| Munch vendor build release property | '+(Prop $vendorProp 'ro.vendor.build.version.release')+' |')
$md.Add('| Munch vendor build SDK property | '+(Prop $vendorProp 'ro.vendor.build.version.sdk')+' |')
$md.Add('| Munch first API level | '+(Prop $vendorProp 'ro.product.first_api_level')+' |')
$md.Add('| Munch vendor board platform | '+(Prop $vendorProp 'ro.board.platform')+' |')
$md.Add('| Munch device manifest target-level | **'+$target+'** |')
$md.Add('| Munch vendor public SELinux version | '+$sepolicy+' |')
$md.Add('')
$md.Add('## Framework matrices from donor system image')
$md.Add('')
$md.Add('| Matrix file | Declared level | HAL count |')
$md.Add('|---|---:|---:|')
foreach($m in $matrices){$md.Add('| '+$m.File+' | '+$(if($m.Level){$m.Level}else{'unspecified'})+' | '+$m.HalCount+' |')}
$hasExact=@($matrices | Where-Object {$_.Level -eq $target}).Count -gt 0
$md.Add('')
$md.Add('- Exact matching framework FCM level '+$target+' in **extracted donor system image**: **'+$(if($hasExact){'YES'}else{'NO'})+'**.')
$md.Add('- Munch vendor declares '+$names.Count+' unique HAL package names across '+@($vendorHalFiles).Count+' XML manifests/fragments.')
$md.Add('- Product/system_ext framework matrices, runtime kernel and device manifests have NOT yet been completely combined by libvintf.')
$md.Add('- AOSP VINTF match rules require device shipping FCM target-level to match a framework compatibility matrix of the same level.')
$md.Add('- Do not change target-level to a newer number without implementing all relevant HAL/kernel and SELinux requirements; doing so is NOT a safe fix.')
$md.Add('')
$md.Add('## Selected hardware HAL packages declared by munch')
$md.Add('')
foreach($n in $names | Where-Object {$_ -match 'android.hardware.(audio|camera|graphics|gnss|wifi|health|keymaster|security|power|biometrics|bluetooth)|vendor.xiaomi.hardware.misys'} ){$md.Add('- '+$n)}
$md.Add('')
$md.Add('## Required next validations')
$md.Add('')
$md.Add('1. Search donor system_ext and product images for any additional FCM level 5 compatibility matrices; this report only proves absence in donor system.')
$md.Add('2. Run a genuine libvintf/checkvintf combination with all framework/device manifests and runtime kernel information before concluding the final boot status.')
$md.Add('3. Audit sepolicy public mapping and vendor kernel features against Android 17 expectations.')
$md.Add('4. Keep all tests read-only. No build/flash of this direct hybrid until these blockers are resolved.')
$out=Join-Path $root 'logs\vintf-preliminary-audit.md'
[IO.File]::WriteAllText($out,([string]::Join("`n",$md)+"`n"),(New-Object System.Text.UTF8Encoding($false)))
Write-Output ('WROTE '+$out)
Write-Output ('VENDOR_TARGET_FCM='+$target+' EXACT_FCM_PRESENT_IN_SYSTEM='+$hasExact+' VENDOR_HAL_NAMES='+$names.Count)
