# Project: BUY/SELL Desktop Controller

**Project type:** Local Windows desktop application\
**Status:** Planning\
**Primary platform:** Windows 10/11\
**Version:** 1.0\
**Purpose:** Manage opposing trades across two separate MetaTrader 5
(MT5) accounts from one simple desktop interface.

------------------------------------------------------------------------

## 1. Project overview

The BUY/SELL Desktop Controller is a lightweight Windows application for
operating and monitoring two separate MT5 trading accounts.

Its central purpose is simple:

> Allow the user to open a BUY position on one MT5 account and a SELL
> position on another MT5 account with one button, then manage and
> monitor those positions from a single side-by-side dashboard.

The application is an execution and monitoring utility. It does not
decide when the market should be traded and does not run an autonomous
trading strategy.

The user decides when to open or close positions.

## 2. Product goals

1.  Connect and manage two MT5 trading accounts.
2.  Assign one account to BUY and the other to SELL.
3.  Open both positions from one **OPEN BOTH** action.
4.  Close the BUY and SELL positions independently.
5.  Close both application-managed positions with one **CLOSE ALL**
    action.
6.  Display live account and position information side by side.
7.  Configure the trading symbol and each account's lot size
    independently.
8.  Keep the application local to the user's Windows laptop.
9.  Keep the interface and operation straightforward, with no
    unnecessary trading features.

## 3. Scope

### 3.1 Account management

The application must allow the user to:

-   Add and edit account profiles.
-   Configure the broker, MT5 login number, server and terminal
    association.
-   Assign an account to the BUY role or SELL role.
-   Connect, disconnect and test each account.
-   See whether each terminal/account is connected and ready.
-   Identify which account is assigned to each trading role.

The initial trading setup requires two configured accounts: one BUY
account and one SELL account. The design may allow additional profiles
later, but additional accounts are not required for the first release.

**Credential handling:** Do not store trading passwords in plaintext.
Prefer logging in through the MT5 terminal itself and storing only the
account metadata the application needs. If credential storage is later
required, use Windows-protected credential storage and provide a way to
remove saved credentials.

### 3.2 Trading controls

The main dashboard must provide these actions:

  -----------------------------------------------------------------------
  Action                              Required behaviour
  ----------------------------------- -----------------------------------
  **OPEN BOTH**                       Submit a BUY order to the assigned
                                      BUY account and a SELL order to the
                                      assigned SELL account, using their
                                      configured lot sizes and the
                                      selected symbol.

  **CLOSE BUY**                       Close the relevant
                                      application-managed BUY position(s)
                                      on the BUY account.

  **CLOSE SELL**                      Close the relevant
                                      application-managed SELL
                                      position(s) on the SELL account.

  **CLOSE ALL**                       Close all relevant
                                      application-managed positions on
                                      both accounts.
  -----------------------------------------------------------------------

The application must show the outcome of each action, including success,
rejection, timeout, or partial execution.

**Important:** Orders on two separate broker accounts cannot be
guaranteed to execute as one atomic transaction. If one order succeeds
and the other fails, the application must clearly show the actual state
of each account. It must not report that both positions opened unless
both executions are confirmed.

The application must not automatically retry an order when the result is
uncertain. It must first check the terminal/broker state to avoid
duplicate positions.

### 3.3 Trading settings

The user must be able to configure:

-   Trading symbol (for example, `XAUUSD.m`).
-   BUY account lot size.
-   SELL account lot size.
-   Permitted price deviation/slippage setting, where supported.
-   Application identifier/magic number used to identify its trades.

The BUY and SELL lot sizes must be independent settings. They may be
equal, but the application must not assume that they always are.

Before submitting an order, validate the symbol, volume limits and
volume step against the relevant broker's symbol specifications. The
application must display validation errors clearly.

### 3.4 Live dashboard

The main screen must show the BUY and SELL accounts side by side.

For each account, display where available:

-   Account login and broker/server.
-   Connection and terminal status.
-   Balance.
-   Equity.
-   Floating profit/loss.
-   Used margin.
-   Free margin.
-   Margin level.
-   Open application-managed positions.
-   Position direction, symbol, volume, entry price and current
    profit/loss.

Also show a combined overview of the two accounts. Combined values must
be calculated from the latest available account data and must be
labelled as combined figures.

The interface should make stale or unavailable data obvious. It must
show the last update time and must not present old data as live data.

### 3.5 Trade history and activity log

Keep a local record of:

-   Order requests and their parameters.
-   Broker/terminal execution results and tickets.
-   Close requests and confirmed close results.
-   Rejections, timeouts and connection failures.
-   Account and settings changes.
-   Timestamps for important actions.

The history should distinguish between an order request being sent and
an execution being confirmed.

## 4. Explicit non-goals

The first release will **not** include:

-   Automated market analysis or trading signals.
-   AI features.
-   Automatic entry or exit decisions.
-   Automatic replenishment of stopped-out accounts.
-   Automatic restarting or cycling of trades.
-   Strategy research, backtesting or optimization.
-   Portfolio intelligence or QT2 functionality.
-   Cloud hosting or a web dashboard.
-   A mobile application.
-   Copy trading or account-to-account fund transfers.

The application only performs actions explicitly initiated by the user
and displays account information.

## 5. Technical direction

The initial implementation is planned around the following stack:

  -----------------------------------------------------------------------
  Layer                   Proposed technology     Responsibility
  ----------------------- ----------------------- -----------------------
  Desktop interface       Python + PySide6        Windows desktop user
                                                  interface

  Local application logic Python                  Account coordination,
                                                  validation and command
                                                  handling

  MT5 integration         MQL5 Expert Advisor     Read account/position
                          bridge(s)               data and execute
                                                  approved commands in
                                                  each MT5 terminal

  Local communication     Authenticated localhost Exchange commands and
                          communication           status between the
                                                  desktop application and
                                                  terminal bridges

  Local database          SQLite                  Account profiles,
                                                  settings, activity and
                                                  trade records

  Packaging               Windows                 Install and run the
                          executable/package      desktop application
                                                  locally
  -----------------------------------------------------------------------

This is the proposed direction, not a reason to add unnecessary
infrastructure. The implementation phase must verify the chosen MT5
integration method against the installed MT5 terminal and broker
environment.

### 5.1 MT5 terminal arrangement

The expected initial arrangement is:

-   One MT5 desktop terminal logged into the BUY account.
-   A separate MT5 desktop terminal logged into the SELL account.
-   A lightweight EA/bridge attached to each terminal.
-   The desktop application communicates with both terminal bridges
    locally.

The user can continue using MT5 Mobile to view the same broker accounts.
The mobile app is not the integration endpoint; trade execution from
this desktop controller requires the MT5 desktop terminals to be running
and connected.

### 5.2 Command and execution flow

For **OPEN BOTH**:

1.  Check that both assigned accounts and their MT5 terminals are
    connected and ready.
2.  Validate the selected symbol and each account's configured lot size.
3.  Submit the BUY and SELL requests to their respective terminal
    bridges as close together as practical.
4.  Collect the result from each terminal.
5.  Verify actual positions and execution tickets.
6.  Display both outcomes. If only one order succeeds, clearly report
    the partial execution and show the open position.

For closing actions:

1.  Identify the application-managed positions on the selected account
    or accounts.
2.  Submit the relevant close requests.
3.  Verify the broker/terminal confirms closure.
4.  Refresh the dashboard and record the result.
5.  If a close fails or remains uncertain, show that state clearly and
    allow the user to inspect and retry deliberately.

The desktop application must not assume that a request succeeded merely
because it was sent.

## 6. Safety and reliability requirements

-   Do not submit trades if the required account or terminal is
    disconnected.
-   Do not submit trades if symbol or volume validation fails.
-   Clearly display which account will receive each order before
    execution.
-   Prevent accidental repeated clicks from creating duplicate orders.
-   Track each command with a unique request identifier.
-   Distinguish pending, confirmed, rejected, failed and unknown
    execution states.
-   Reconcile actual MT5 positions after timeouts, application restarts
    and uncertain responses.
-   Use an application-specific magic number and other appropriate
    identifiers to distinguish its positions.
-   By default, closing actions must target only positions
    opened/managed by this application. Do not close unrelated manual
    trades.
-   Provide a deliberate confirmation for **CLOSE ALL**.
-   Keep a local activity log.
-   Handle a disconnected terminal or failed account without falsely
    showing success for the other account.
-   Do not expose account passwords, tokens or other secrets in logs.

The application is a trade-management tool, not a guarantee against
trading losses, slippage, rejected orders, broker outages or network
failures.

## 7. User interface outline

### Main dashboard

The main dashboard should prioritize a clear side-by-side layout:

**BUY account panel** - Account identity and connection status. -
Balance, equity, floating P/L, margin and free margin. - Its
application-managed open positions. - **CLOSE BUY** control.

**SELL account panel** - Account identity and connection status. -
Balance, equity, floating P/L, margin and free margin. - Its
application-managed open positions. - **CLOSE SELL** control.

**Shared controls** - Selected trading symbol. - BUY lot size. - SELL
lot size. - **OPEN BOTH** button. - **CLOSE ALL** button. - Combined
account overview. - Recent activity/execution status.

### Other screens

Keep navigation minimal:

1.  **Dashboard** --- live side-by-side account view and trading
    controls.
2.  **Accounts** --- add, edit, assign and test MT5 account/terminal
    profiles.
3.  **Settings** --- symbol, lot sizes, execution settings and
    application identifiers.
4.  **History** --- past order requests, confirmed executions, closes
    and errors.

## 8. Development phases

### Phase 1 --- Project foundation

-   Create the application structure.
-   Set up the Python environment and dependencies.
-   Create the SQLite database and initial schema.
-   Build the PySide6 application shell and dashboard layout.
-   Document and test the local MT5 communication approach.

### Phase 2 --- MT5 account integration

-   Set up two separate MT5 desktop terminal instances.
-   Build and install the lightweight EA/bridge for each terminal.
-   Connect the application to both terminals.
-   Read account identity, connection state and account metrics.
-   Verify that the BUY and SELL role assignments are correct.

### Phase 3 --- Trading controls

-   Implement independent lot-size settings.
-   Implement **OPEN BOTH**.
-   Implement **CLOSE BUY** and **CLOSE SELL**.
-   Implement **CLOSE ALL**.
-   Verify actual execution results and handle partial or uncertain
    outcomes.

### Phase 4 --- Live dashboard and history

-   Display live account metrics side by side.
-   Display application-managed positions.
-   Add combined account figures.
-   Record activity and execution history.
-   Show connection and data freshness clearly.

### Phase 5 --- Testing and packaging

-   Test using demo accounts before any live-account use.
-   Test disconnected terminals, rejected orders, invalid volumes and
    symbol errors.
-   Test one-sided execution and failed closing requests.
-   Test repeated clicks, timeouts and application restarts.
-   Package the application for local Windows use.
-   Write setup and operating instructions.

Each phase must be tested before moving to the next. Do not build later
features ahead of the agreed scope.

## 9. Initial acceptance criteria

The first release is considered functionally complete when:

-   The user can configure and connect two separate MT5 accounts.
-   The application correctly identifies and displays the BUY and SELL
    accounts.
-   The user can set separate lot sizes and a trading symbol.
-   One **OPEN BOTH** action submits the two opposing orders to the
    correct accounts.
-   The application reports each order's real execution outcome,
    including partial success.
-   The user can close the BUY position independently.
-   The user can close the SELL position independently.
-   One **CLOSE ALL** action closes the application's managed positions
    on both accounts.
-   Balance, equity, floating P/L and margin information update on the
    dashboard.
-   The application records order and close activity locally.
-   Failed, delayed or uncertain operations are visible and are never
    falsely reported as successful.
-   The application runs locally on Windows without requiring a cloud
    service.

## 10. Scope protection

Keep this project intentionally small.

When considering a new feature, ask:

> Is this necessary to manage the two MT5 accounts, open both opposing
> positions, close positions, or view account information?

If not, leave it out of the first release.

Do not turn this project into QT2 or another comprehensive trading
platform. Build the simplest reliable tool that fulfills the
requirements above.

------------------------------------------------------------------------

**Core product definition:** A local Windows desktop controller that
connects to two MT5 accounts, opens a BUY and SELL position with one
action, allows each side or both sides to be closed, and displays both
accounts live side by side.
