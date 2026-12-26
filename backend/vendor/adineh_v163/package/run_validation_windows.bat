@echo off
setlocal
cd /d %~dp0
echo === CORE ENGINE ===
cd core_engine
python -m pytest -q
if errorlevel 1 exit /b 1
python -m compileall -q src tests
if errorlevel 1 exit /b 1
python validate_bundle.py
if errorlevel 1 exit /b 1
python scripts\validate_sql_static.py
if errorlevel 1 exit /b 1
cd ..
echo === IRAN INGREDIENT BANK ===
cd iran_ingredient_bank
python -m pytest -q tests
if errorlevel 1 exit /b 1
python src\validate_bank.py
if errorlevel 1 exit /b 1
cd ..
echo === TRANSFER PACKAGE ===
python validate_transfer_package.py
if errorlevel 1 exit /b 1
echo ALL CHECKS PASSED
