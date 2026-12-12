# Security Policy

## Supported Versions

Security fixes are applied to the latest release on `main`.

## Reporting a Vulnerability

Please do **not** open a public issue for security problems. Report privately through
GitHub's **Security → Report a vulnerability** advisory tab (or email the maintainer).

Include:

- A description of the issue and its impact
- Steps to reproduce (a minimal request or payload)
- The version/commit affected

You can expect an acknowledgement within a few days and a coordinated fix before disclosure.

## Security Model

- The app stores personal reflections in a local SQLite database on the user's device and
  never uploads them by default.
- LLM and TTS providers receive only the text needed for the requested reflection.
- API keys are read from the environment (`.env`) and are never returned by any endpoint.
- `/api/v1/telegram/webhook` validates `X-Telegram-Bot-Api-Secret-Token` in constant time when
  `TELEGRAM_WEBHOOK_SECRET` is configured.
- Per-IP rate limiting and security headers (CSP, HSTS on HTTPS, nosniff, frame options) are
  applied by `app/middleware.py`.

Please keep secrets out of commits, logs, and screenshots.
