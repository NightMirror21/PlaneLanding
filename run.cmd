@echo off
setlocal
chcp 65001 >nul

pushd "%~dp0"
python main.py %*
set "APP_EXIT_CODE=%ERRORLEVEL%"
popd

if not "%APP_EXIT_CODE%"=="0" (
    echo.
    echo Не удалось запустить программу. Код ошибки: %APP_EXIT_CODE%
    echo Проверьте установку Python и зависимостей из requirements.txt.
    pause
)

exit /b %APP_EXIT_CODE%
