@echo off
setlocal
cd /d "%~dp0"
echo ==============================================
echo   Emulate Tool - puxar atualizacoes do RLAT original
echo ==============================================
git fetch upstream
if errorlevel 1 (
  echo Nao consegui buscar o original - confira a internet.
  pause
  exit /b 1
)
for /f %%N in ('git rev-list --count HEAD..upstream/main') do set NOVOS=%%N
if "%NOVOS%"=="0" (
  echo Nada novo no original.
  pause
  exit /b 0
)
echo.
echo Commits novos no original:
git log --oneline HEAD..upstream/main
echo.
echo Arquivos que mudaram:
git diff --stat HEAD...upstream/main
git diff HEAD...upstream/main > upstream_diff.txt
echo.
echo Revise (ou peca pro Claude revisar) o upstream_diff.txt antes de continuar: e codigo de outra pessoa.
echo Feche esta janela para cancelar, ou
pause
git merge --no-edit upstream/main
if errorlevel 1 (
  echo.
  echo Conflito: mantenha as linhas # EMULATE e a versao nova do original no resto.
  echo Depois: git add . e git commit
  pause
  exit /b 1
)
echo.
echo Juntado! Agora:
echo   1. Em CooldownIndicator.py: APP_VERSION = "^<versao do original^>.1"   (linha marcada # EMULATE)
echo   2. .venv\Scripts\python -m pytest tests
echo   3. build_exe.bat admin
echo   4. Publique (README_BUILD.txt, "PUBLICAR UMA VERSAO NOVA")
pause
