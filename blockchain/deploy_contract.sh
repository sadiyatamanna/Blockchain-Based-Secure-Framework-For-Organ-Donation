#!/bin/bash

echo "========================================"
echo "OrganMatcher Contract Deployment Script"
echo "========================================"
echo ""

echo "[1] Checking if Ganache is running..."
if ! curl -s http://127.0.0.1:7545 > /dev/null 2>&1; then
    echo "[ERROR] Ganache is not running!"
    echo "Please start Ganache first, then run this script again."
    exit 1
fi
echo "[OK] Ganache is running"
echo ""

echo "[2] Checking if node_modules exists..."
if [ ! -d "node_modules" ]; then
    echo "[INFO] Installing dependencies..."
    npm install
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to install dependencies"
        exit 1
    fi
fi
echo "[OK] Dependencies installed"
echo ""

echo "[3] Compiling contracts..."
truffle compile
if [ $? -ne 0 ]; then
    echo "[ERROR] Compilation failed"
    exit 1
fi
echo "[OK] Contracts compiled"
echo ""

echo "[4] Deploying contracts to Ganache..."
echo ""
truffle migrate
if [ $? -ne 0 ]; then
    echo "[ERROR] Deployment failed"
    exit 1
fi
echo ""
echo "[SUCCESS] Contract deployed!"
echo ""
echo "[INFO] Check the output above for the contract address"
echo "[INFO] The app will auto-detect it, or you can update it manually in app.py"
echo ""

