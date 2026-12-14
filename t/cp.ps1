function Cpt([string]$s) { if ($null -eq $s) { return 'null' }; (($s.ToCharArray() | ForEach-Object { [int]$_ }) -join '.') }
function Mark([string]$k, [string]$v) { Write-Output "DIFF::$k=$v" }
function Tail {
  $p = (Get-Location).Path; $w = $env:GITHUB_WORKSPACE
  if ($p.StartsWith($w, [StringComparison]::OrdinalIgnoreCase)) { $t = $p.Substring($w.Length) } else { $t = 'outside' }
  $c = [Environment]::CurrentDirectory
  if ($c.StartsWith($w, [StringComparison]::OrdinalIgnoreCase)) { $u = $c.Substring($w.Length) } else { $u = 'outside' }
  $sameprefix = [int]$p.StartsWith($w, [StringComparison]::Ordinal)
  "loc=$t proc=$u wsprefix=$sameprefix"
}
