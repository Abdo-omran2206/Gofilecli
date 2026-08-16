@echo off
setlocal

echo Installing dependencies...
python -m pip install -r requirements.txt pyinstaller

echo Building single-file executable...
python -m PyInstaller --clean --noconfirm main.spec 

if exist "dist\Gofilecli.exe" (
    echo.
    echo Build complete: dist\Gofilecli.exe
) else (
    echo.
    echo Build failed. Check the output above for errors.
    exit /b 1
)

endlocal
