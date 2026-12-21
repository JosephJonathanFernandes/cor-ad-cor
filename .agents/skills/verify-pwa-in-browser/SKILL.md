---
name: verify-pwa-in-browser
description: Launches Cor ad Cor locally and verifies the PWA in a real browser (tabs, forms, new cards, console errors), then cleans up test data and stops the server. Use after frontend changes or before declaring a UI feature done. Don't use for API-only changes that pytest already covers.
---

# Verify the PWA in a Browser

## 1. Start the server

- Run `.venv\Scripts\python run.py` as a background process.
- It selects the first free port from 8010; confirm the printed `http://127.0.0.1:<port>` before browsing.

## 2. Open the app

- Open `http://127.0.0.1:<port>` in the in-app browser.
- Wait for real content, not just the shell: prayers/devotions lists populated and placeholders replaced.
- If the page was opened before the server was ready, reload once.

## 3. Check for errors

- Read console messages at `error` and `warning` level.
- Any uncaught error or failed API request is a failure; fix it before continuing.

## 4. Exercise the change

- Drive the UI with `browser.evaluate` assertions rather than fixed sleeps where possible: click tabs, submit forms, toggle filters, advance the rosary, open dialogs.
- For each new feature assert both the visible DOM result and the persisted state (localStorage / API list).
- Example sanity checks: source tabs switch panes, companion tabs switch panels, settings font scale updates `html[data-font-scale]`, new cards load from their endpoints.

## 5. Clean up

- Delete any rows created during verification (test intentions, novenas, custom prayers, bookmarks, journal entries) through the UI or API.
- Toggle highlights back off; reset beads and font scale.
- Confirm the cleanup by re-reading the list endpoints.

## 6. Stop and report

- Stop the server: `Get-NetTCPConnection -LocalPort <port> -State Listen | Select-Object -ExpandProperty OwningProcess | Stop-Process -Force`.
- Report: what was checked, console result, and any leftover data.

## Limits

- Lighthouse may be unavailable in the desktop browser build (`browser.unsupported`). Do not treat that as a product failure; record it as "not available here" and rely on the console plus DOM assertions.
- Docker builds require a running Docker daemon; skip them if it is not available and say so.
