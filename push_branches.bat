@echo off
setlocal EnableDelayedExpansion
cd /d %~dp0

:: ============================================================
::  push_branches.bat - kirim BRANCH AKTIF saja ke GitHub (origin)
::  dan GitLab (gitlab), upstream di-set (-u). Tanpa --force, tanpa
::  commit, tanpa tag. Dijalankan oleh user, tidak pernah oleh Claude.
::  Perubahan yang belum di-commit TIDAK ikut terkirim.
:: ============================================================

if exist .git\index.lock del /f .git\index.lock

for /f %%b in ('git branch --show-current') do set "BR=%%b"
if "%BR%"=="" ( echo GAGAL: tidak ada branch aktif. & goto :end )
if "%BR%"=="main" ( echo BERHENTI: jangan push main dari sini, pakai release_main.bat. & goto :end )

echo Branch aktif: %BR%
git status -sb | findstr /b "##"
echo.
echo Belum di-commit ^(tidak ikut terkirim^):
git status --short --untracked-files=no | find /c /v ""
echo.
set /p OK=Push %BR% ke origin dan gitlab? [y/N]: 
if /i not "%OK%"=="y" ( echo Dibatalkan. & goto :end )

set "FAIL="
for %%R in (origin gitlab) do (
    echo.
    echo --- %%R : %BR% ---
    git push -u %%R %BR%
    if errorlevel 1 set "FAIL=!FAIL! %%R"
)

echo.
if "%FAIL%"=="" ( echo === Selesai: terkirim ke origin dan gitlab === ) else ( echo === GAGAL di:%FAIL% - ditolak berarti riwayat remote beda, JANGAN force === )

:end
echo.
pause
