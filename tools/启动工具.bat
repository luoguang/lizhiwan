@echo off
chcp 65001 >nul
cd /d "%~dp0.."
set "PYW=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw"
"%PYW%" "tools\gui.pyw"
