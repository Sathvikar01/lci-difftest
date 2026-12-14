# Shape of a path value: no host data, only its form.
function Shape([string]$p) {
  if ($null -eq $p -or $p -eq '') { return 'unset' }
  if ($p -match '^([A-Za-z]):') { $d = if ($matches[1] -cmatch '[A-Z]') { 'U' } else { 'L' } }
  elseif ($p.StartsWith('\\')) { $d = 'unc' }
  elseif ($p.StartsWith('/')) { $d = 'posix' }
  else { $d = 'rel' }
  $fs = [int]$p.Contains('/')
  $bs = [int]$p.Contains('\')
  $tr = [int]($p.EndsWith('\') -or $p.EndsWith('/'))
  $tl = [int]($p -match '~\d')
  $dot = [int]($p -match '[\\/]\.\.?([\\/]|$)')
  $rest = if ($p.Length -gt 2) { $p.Substring(2) } else { '' }
  $dbl = [int]($rest -match '[\\/]{2}')
  $ex = if (Test-Path -LiteralPath $p -PathType Container) { 'd' } elseif (Test-Path -LiteralPath $p -PathType Leaf) { 'f' } else { 'n' }
  "drv=$d fs=$fs bs=$bs trail=$tr tilde=$tl dot=$dot dbl=$dbl ex=$ex"
}
function Mark([string]$k, [string]$v) { Write-Output "DIFF::$k=$v" }
function Rel([string]$a, [string]$b) {
  if ($a -ceq $b) { 'same' } elseif ($a -ieq $b) { 'case' } else { 'diff' }
}
