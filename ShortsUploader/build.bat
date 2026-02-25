@echo off
echo ========================================
echo   Building ShortsUploader executable
echo ========================================
echo.

pyinstaller ^
    --onefile ^
    --windowed ^
    --icon=assets/icon.ico ^
    --name=ShortsUploader ^
    --add-data "assets;assets" ^
    --hidden-import=google.auth ^
    --hidden-import=google.auth.transport ^
    --hidden-import=google.auth.transport.requests ^
    --hidden-import=google_auth_oauthlib ^
    --hidden-import=google_auth_oauthlib.flow ^
    --hidden-import=googleapiclient ^
    --hidden-import=googleapiclient.discovery ^
    --hidden-import=googleapiclient.http ^
    --hidden-import=httplib2 ^
    --hidden-import=cryptography ^
    --hidden-import=cryptography.fernet ^
    --hidden-import=PIL ^
    --hidden-import=requests ^
    main.py

echo.
if exist dist\ShortsUploader.exe (
    echo Build successful! Executable is in dist\ShortsUploader.exe
) else (
    echo Build FAILED. Check the output above for errors.
)
echo.
pause
