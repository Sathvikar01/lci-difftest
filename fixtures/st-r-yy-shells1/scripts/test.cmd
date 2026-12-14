@echo off
echo DIFF::testcmd=start
findstr /c:"NOT-THERE" scripts\test.cmd >nul
echo DIFF::testcmd.el=%ERRORLEVEL%
