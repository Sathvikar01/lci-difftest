param([string]$Path, [string]$Key)
# Prints the bytes of a step script (hash, size, BOM, line ends, first/last
# line, extension) and the normalized command line of the step process.
$b = [IO.File]::ReadAllBytes($Path)
$sha = [Security.Cryptography.SHA256]::Create()
$h = -join ($sha.ComputeHash($b) | ForEach-Object { $_.ToString('x2') })
$head = -join ($b[0..2] | ForEach-Object { $_.ToString('x2') })
$cr = @($b | Where-Object { $_ -eq 13 }).Count
$lf = @($b | Where-Object { $_ -eq 10 }).Count
$lines = [IO.File]::ReadAllLines($Path)
Write-Output "DIFF::${Key}_sha=$h"
Write-Output "DIFF::${Key}_bytes=len=$($b.Length) head=$head cr=$cr lf=$lf ext=$([IO.Path]::GetExtension($Path)) endsnl=$($b[-1] -eq 10)"
Write-Output "DIFF::${Key}_first=$($lines[0])"
Write-Output "DIFF::${Key}_last=$($lines[-1])"
if ($env:ZG_NOCL) { return }
$cl = if ($env:ZG_CL) { $env:ZG_CL } else { [Environment]::CommandLine }
$cl = $cl.Replace($Path, '{0}')
$cl = $cl -replace '^\s*("[^"]*"|\S+)\s*', ''
Write-Output "DIFF::${Key}_cl=$cl"
if (-not $env:ZG_CL) {
  $a = [Environment]::GetCommandLineArgs() | Select-Object -Skip 1 | ForEach-Object { $_.Replace($Path, '{0}') }
  Write-Output "DIFF::${Key}_argv=$($a -join '|')"
}
