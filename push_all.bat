@echo off
cd /d %~dp0

:: ============================================================
::  push_all.bat - kirim branch aktif + tag ke GitHub (origin),
::  dan branch aktif SAJA (tanpa tag) ke GitLab (gitlab).
::  Tanpa --force, tanpa commit.
::  Dijalankan oleh user, tidak pernah oleh Claude.
:: ============================================================

if exist .git\index.lock del /f .git\index.lock

for /f %%b in ('git branch --show-current') do set "BR=%%b"
if "%BR%"=="" ( echo GAGAL: tidak ada branch aktif. & goto :end )
if "%BR%"=="main" ( echo BERHENTI: jangan push main dari sini, pakai release_main.bat. & goto :end )

echo Branch: %BR%
git status -sb | findstr /b "##"
echo.
set /p OK=Push %BR% ke origin (+tag) dan gitlab (tanpa tag)? [y/N]: 
if /i not "%OK%"=="y" ( echo Dibatalkan. & goto :end )

set "FAIL="
echo.
echo --- GitHub (origin) ---
git push --follow-tags origin %BR%
if errorlevel 1 set "FAIL=%FAIL% origin"

echo.
echo --- GitLab (gitlab) ---
git push gitlab %BR%
if errorlevel 1 set "FAIL=%FAIL% gitlab"

echo.
if "%FAIL%"=="" ( echo === Selesai: terkirim ke origin dan gitlab === ) else ( echo === GAGAL di:%FAIL% - cek pesan di atas === )

:end
echo.
pause
