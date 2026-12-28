@echo off
setlocal
pushd "%~dp0" || exit /b 1
node installer.cjs --rapide
set "result=%errorlevel%"
popd
if not "%result%"=="0" (
  echo Teranga - lancement interrompu. Consulte le dernier message ci-dessus.
  pause
)
exit /b %result%
