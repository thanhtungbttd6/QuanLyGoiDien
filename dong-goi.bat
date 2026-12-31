@echo off
rem Tao file .exe gui khach, ket qua nam trong thu muc dong-goi.
call "%~dp0chay.bat" --dong-goi %*
if errorlevel 1 exit /b 1
if defined CI exit /b 0
start "" "%~dp0dong-goi"
pause
