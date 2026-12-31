param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$source=Join-Path $root 'work\munch\partitions\vendor_a.img'
$outDir=Join-Path $root 'work\compat-lab\m13-stock-hal-elf'
$dest=Join-Path $outDir 'vendor'
$expected='8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2'
if((Get-Item -LiteralPath $source).Length -ne 1127686144){throw 'vendor_a length mismatch'}
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected){throw 'original vendor SHA mismatch'}
$names=@(
'bin/hw/android.hardware.biometrics.fingerprint@2.1-service'
'bin/hw/android.hardware.wifi@1.0-service'
'lib64/hw/fingerprint.fpc.so'
'lib64/hw/fingerprint.goodix.so'
'lib/hw/fingerprint.fpc.so'
'lib/hw/fingerprint.goodix.so'
'lib64/libgoodixhwfingerprint.so'
'lib64/libwifi-hal.so'
'lib64/libwifi-hal-qcom.so'
'lib64/libcld80211.so'
'lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so'
)
if($VerifyOnly){
  foreach($name in $names){$f=Join-Path $dest $name.Replace('/','\');if(-not(Test-Path -LiteralPath $f -PathType Leaf)){throw "Missing extracted file $name"}}
  'EXTRACTED_SOURCE_FILES_PRESENT='+$names.Count
  exit 0
}
if(Test-Path $outDir){
  if(@(Get-ChildItem -LiteralPath $outDir -Recurse -Force -ErrorAction Stop).Count -gt 0){
    throw "Output has content, refuse overwrite $outDir"
  }
}else{New-Item -ItemType Directory -Path $outDir -ErrorAction Stop |Out-Null}
$shell=Join-Path $PSScriptRoot 'extract-m13-stock-hal-elf.sh'
if(-not(Test-Path -LiteralPath $shell -PathType Leaf)){throw 'POSIX extraction script absent'}
$vol1=$source+':/rom/vendor_a.img:ro'
$vol2=$outDir+':/out:rw'
$vol3=$shell+':/scripts/extract-m13.sh:ro'
& docker run --rm --network none -v $vol1 -v $vol2 -v $vol3 --entrypoint sh hyperos4-erofs:local /scripts/extract-m13.sh
if($LASTEXITCODE -ne 0){throw "docker EROFS extract failed exit $LASTEXITCODE. Host files kept for audit; do not retry without checkpoint."}
foreach($name in $names){$f=Join-Path $dest $name.Replace('/','\');if(-not(Test-Path -LiteralPath $f -PathType Leaf)){throw "Missing selected extracted file $name"}}
'M13_SOURCE_SELECTIVE_HAL_EXTRACT_DONE'
