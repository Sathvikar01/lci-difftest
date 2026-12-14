param([string]$Pre, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Names)
$all = @(Get-CimInstance Win32_Process | ForEach-Object { $_.CommandLine } | Where-Object { $_ })
foreach ($m in $Names) {
  $re = '(\s|^|")sjbg_' + $m + '(\s|"|$)'
  $hit = [int][bool]($all | Where-Object { $_ -match $re })
  Write-Output "DIFF::${Pre}_$m=$hit"
}
$global:LASTEXITCODE = 0
