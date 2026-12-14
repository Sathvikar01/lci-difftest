@for %%f in (%1) do @echo DIFF::sz_%~2=%%~zf
@for /f "skip=1 tokens=*" %%h in ('certutil -hashfile %1 SHA256') do @(echo DIFF::h_%~2=%%h& exit /b 0)
