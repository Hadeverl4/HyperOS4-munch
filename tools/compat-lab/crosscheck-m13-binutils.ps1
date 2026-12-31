param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$report=Join-Path $root 'logs\compat-lab\kernel\m13-stock-original-hal-elf-needed-v1.json'
$elf=Join-Path $root 'work\compat-lab\m13-stock-hal-elf\vendor'
$j=Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json
if($j.files.Count -ne 11){throw 'not 11 source ELF'}
$mount=$elf+':/src/vendor:ro'
$count=0
foreach($file in $j.files){
  $inputName='/src/vendor/'+$file.path
  $lines=@(& docker run --rm --network none -v $mount --entrypoint readelf hyperos4-elf-lab:local -W -h -l -d $inputName)
  if($LASTEXITCODE -ne 0){throw "Independent binutils readelf failed: $($file.path)"}
  $s=$lines -join [Environment]::NewLine
  if(-not $s.Contains('Class:') -or -not $s.Contains('Machine:') -or -not $s.Contains('(NEEDED)')){
    throw "Truncated readelf -h/-l/-d result for $($file.path)"
  }
  if(-not $s.Contains('Class:                             '+$file.elfClass)){
    throw "Independent ELF class mismatch $($file.path)"
  }
  if(-not ($s -match ('Machine:\s+'+[regex]::Escape($file.machine)))){
    throw "Independent ELF machine mismatch $($file.path)"
  }
  $deps=@($lines|Select-String -Pattern 'Shared library: \[([^\]]+)\]' |
    ForEach-Object {$_.Matches[0].Groups[1].Value})
  if(($deps -join '|') -ne (@($file.dynamicNeeded) -join '|')){
    throw "Independent DT_NEEDED differs from Node source ELF parser: $($file.path)"
  }
  if($file.interpreter){
    if(-not $s.Contains('Requesting program interpreter: '+$file.interpreter)){
      throw "Independent PT_INTERP mismatch: $($file.path)"
    }
  }
  if($null -ne $file.soname){
    if(-not $s.Contains('Library soname: ['+$file.soname+']')){
      throw "Independent SONAME differs: $($file.path)"
    }
  }
  'READELF_SHA_PINNED_PASS '+$file.path+' arch='+$file.machine+' needed='+$deps.Count
  $count++
}
if($count -ne 11){throw 'missing readelf checks'}
'M13_11_OF_11_BINUTILS_READELF_HEADER_INTERP_NEEDED_SONAME_MATCH'
