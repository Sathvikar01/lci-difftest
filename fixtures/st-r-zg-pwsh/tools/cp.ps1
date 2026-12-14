param([string]$Key, [string]$Text)
# Prints the UTF-16 code units of an argument (and of stdin with -Key ending in _pipe).
if ($Key.EndsWith('_pipe')) { $Text = [Console]::In.ReadToEnd().TrimEnd("`r", "`n") }
$u = ($Text.ToCharArray() | ForEach-Object { [int]$_ }) -join ','
Write-Output "DIFF::${Key}=$u"
