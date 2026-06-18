@echo off
echo ========================================
echo OrganMatcher Contract Deployment Script
echo ========================================
echo.

echo [1] Checking if Ganache is running...
curl -s http://127.0.0.1:7545 >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Ganache is not running!
    echo Please start Ganache first, then run this script again.
    pause
    exit /b 1
)
echo [OK] Ganache is running
echo.

echo [2] Checking if node_modules exists...
if not exist "node_modules" (
    echo [INFO] Installing dependencies...
    call npm install
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
)
echo [OK] Dependencies installed
echo.

echo [3] Compiling contracts...
call truffle compile
if %errorlevel% neq 0 (
    echo [ERROR] Compilation failed
    pause
    exit /b 1
)
echo [OK] Contracts compiled
echo.

echo [4] Deploying contracts to Ganache...
echo.
call truffle migrate
if %errorlevel% neq 0 (
    echo [ERROR] Deployment failed
    pause
    exit /b 1
)
echo.
echo [SUCCESS] Contract deployed!
echo.
echo [INFO] Check the output above for the contract address
echo [INFO] The app will auto-detect it, or you can update it manually in app.py
echo.
pause

