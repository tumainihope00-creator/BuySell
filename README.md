# BUY/SELL Desktop Controller

A local Windows desktop application for manually opening and closing application-managed
positions on one BUY MT5 account and one SELL MT5 account.

## Features

- Side-by-side BUY and SELL account dashboard
- OPEN BOTH, CLOSE BUY, CLOSE SELL and confirmed CLOSE ALL
- Independent lot sizes and application magic number
- SQLite account, settings, command and activity persistence
- Authenticated loopback HTTP bridge to two MT5 Expert Advisors
- Mockable and tested command-routing and validation logic
- No cloud service and no passwords stored by the application

## Safety

This is an execution utility. It does not choose trades or make trading decisions.
Always test with demo accounts first. The application closes only positions with the
configured magic number. Cross-account execution is not atomic; partial success is
reported independently.

## Prerequisites

- Windows 10 or 11
- MetaTrader 5 desktop terminals
- Two demo accounts initially
- Python 3.11 or newer
- PySide6

## Installation

From PowerShell:

```powershell
Set-Location <project-folder>
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

This creates `.venv`, installs dependencies and runs the automated tests.

## MT5 setup

1. Start two separate MT5 desktop instances or installations.
2. Log Terminal A into the BUY demo account and Terminal B into the SELL demo account.
3. Copy `mt5\BuyBridge.mq5` into the BUY terminal's `MQL5\Experts` folder.
4. Copy `mt5\SellBridge.mq5` into the SELL terminal's `MQL5\Experts` folder.
5. Open each source in MetaEditor and compile it.
6. Attach `BuyBridge` only to the BUY terminal and `SellBridge` only to the SELL terminal.
7. Set each bridge's `TerminalID` to a unique value.
8. Set `ExpectedLogin` and `ExpectedServer` to the intended account values.
9. Set `BridgeToken` to the value shown in **Settings** in the desktop application.
10. Set `ApplicationMagic` consistently in both bridges and the desktop Settings page.

In MT5: **Tools > Options > Expert Advisors**, enable **Allow WebRequest for listed URL**
and add:

```text
http://127.0.0.1:8765
```

For this to work reliably, the desktop application must run before the EAs start polling.
The EA does not store or send passwords. Account authentication remains inside MT5.

## Application setup

1. Run `.\.venv\Scripts\python.exe main.py`.
2. Open **Accounts**, add the BUY account profile and SELL account profile.
3. Enter login, broker, server, terminal ID and terminal path.
   Select an account and choose **Launch Selected Terminal** to start the MT5 executable at its saved path.
4. Open **Settings**, configure the symbol, lot sizes, deviation and magic number.
5. Copy the bridge token into both EAs.
6. Compile and start both EAs.
7. Wait for each account panel to show READY.

## Running and testing

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q
```

The database is stored under:

```text
%LOCALAPPDATA%\BuySellController\buysell.sqlite3
```

## Building

After setup:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build.ps1
```

The executable is written to `dist\BuySellController`.

## Real-world verification status

The MT5 EAs and local HTTP protocol are implemented, but live MT5 demo-account execution
cannot be claimed verified unless you test it on a Windows machine with two MT5 terminals.
The mock test suite is included. Run all demo-account scenarios before any live use.
