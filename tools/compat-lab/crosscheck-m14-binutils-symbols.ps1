param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$source=Get-Content -LiteralPath (Join-Path $root 'logs\compat-lab\kernel\m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if($source.status -ne 'M14_ORIGINAL_A14_VS_DONOR_A17_ELF_DYNAMIC_SYMBOL_AND_LINKER_SOURCE_TRIAGE_NOT_RUNTIME'){throw 'M14 source report unexpected'}
$mount=$root+':/src:ro'
$syms=@{}
foreach($rec in $source.sources){
  $s='/src/'+($rec.path.Replace('\','/'))
  $lines=@(& docker run --rm --network none -v $mount --entrypoint readelf hyperos4-elf-lab:local -W --dyn-syms $s)
  if($LASTEXITCODE -ne 0){throw ('readelf exited nonzero for '+$rec.id)}
  $exports=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
  $imports=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
  foreach($line in $lines){
    $m=[regex]::Match($line,'^\s*\d+:\s+\S+\s+\d+\s+\S+\s+(GLOBAL|WEAK)\s+(DEFAULT|PROTECTED|HIDDEN|INTERNAL)\s+(\S+)\s+(\S+)(?:\s+\(\d+\))?\s*$')
    if(-not $m.Success){continue}
    $vis=$m.Groups[2].Value;$sec=$m.Groups[3].Value
    # GNU readelf decorates some st_name with @VER and a '(N)' marker.
    # The Node parser reads the raw .dynstr st_name (unversioned bytes).
    $name=($m.Groups[4].Value -replace '@@?[^@ ]+$','')
    if($sec -eq 'UND'){$null=$imports.Add($name)}
    elseif($vis -eq 'DEFAULT' -or $vis -eq 'PROTECTED'){$null=$exports.Add($name)}
  }
  if($exports.Count -ne $rec.exportedCount -or $imports.Count -ne $rec.importedCount){
    throw ('readelf dynamic export/import symbols mismatch '+$rec.id+' exp='+$exports.Count+' got='+$imports.Count+' expected='+$rec.exportedCount+'/'+$rec.importedCount)
  }
  $syms[$rec.id]=@{exported=$exports;imported=$imports}
  Write-Output ('READELF_DYNSYM_PASS '+$rec.id+' export='+$exports.Count+' import='+$imports.Count)
}
$o=$syms['stockA14FingerprintExtension'].exported
$d=$syms['donorA17FingerprintExtension'].exported
$s=$syms['originalFingerprintService'].imported
$oldOnly=@($o|Where-Object{-not $d.Contains($_)}|Sort-Object)
$donorOnly=@($d|Where-Object{-not $o.Contains($_)}|Sort-Object)
$oldImports=@($s|Where-Object{$o.Contains($_)}|Sort-Object)
$missing=@($oldImports|Where-Object{-not $d.Contains($_)})
if(($oldOnly -join '|') -ne (@($source.fingerprintExtension.stockOnlyExports) -join '|') -or
  ($donorOnly -join '|') -ne (@($source.fingerprintExtension.donorOnlyExports) -join '|') -or
  ($oldImports -join '|') -ne (@($source.fingerprintExtension.originalFingerprintServiceUndefinedSymbolsExportedByStockExtension) -join '|') -or
  $missing.Count -ne $source.fingerprintExtension.thoseOriginalServiceImportsMissingFromExaminedDonorExtensionExports.Count){
  throw 'Independent fingerprint extension symbol set comparison disagrees'
}
foreach($x in $source.wifiSystemIface.originalImportSymbolMatches){
  $matches=@($syms[$x.requestor].imported|Where-Object{$syms['stockA14WifiIface'].exported.Contains($_)}|Sort-Object)
  if(($matches -join '|') -ne (@($x.originalSourceWifiInterfaceExportSymbolImportMatches) -join '|')){throw ('Wifi interface import matches differ '+$x.requestor)}
}
Write-Output ('M14_BINUTILS_SEVEN_OF_SEVEN_SOURCE_DYNSYM_MATCH stockOnly='+$oldOnly.Count+' donorOnly='+$donorOnly.Count+' oldServiceImportsMatch='+$oldImports.Count+' missingDonorServiceImports='+$missing.Count)
