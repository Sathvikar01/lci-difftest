param([string]$Name = "app")
Write-Output "DIFF::ps1.$Name=start"
& cmd /c "exit 2"
Write-Output "DIFF::ps1.$Name.lec=$LASTEXITCODE"
