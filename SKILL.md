---
name: qa-chromium-termux
description: QA and testing workflow for web applications on Android Termux using Chromium or the Android browser instead of Playwright. Use when Codex needs to test, audit, browser-check, responsive-check, performance-smoke-test, security-smoke-test, or validate a local or deployed web app from Termux, especially when Playwright is unavailable, unwanted, or should be replaced by Chromium Termux.
---

# QA Chromium Termux

## Overview

Use this skill to run a production-minded QA pass for web apps from Termux without Playwright. Prefer existing project tests first, then validate the running app with Chromium/Android browser, HTTP probes, security header checks, responsive manual passes, and focused bug reports.

Use the skill in one of three modes:

- Quick smoke: one or two key routes, deterministic checks that already exist, `doctor`, `probe`, and a visible browser pass.
- Regression check: only the changed routes/features plus related API/auth/error states.
- Full QA: repository inspection, deterministic checks, production-like server, route probes, responsive/browser pass, security/performance smoke checks, and a severity-ranked report.

## Core Workflow

1. Clarify scope from the user's request: quick smoke, regression check, or full QA. If unclear, default to regression for a specific change and full QA for a whole app.
2. Inspect the repo before testing. Read package scripts, framework config, env examples, test folders, middleware, API routes, build/deploy files, and any existing QA docs.
3. Run existing deterministic checks first: lint, typecheck, unit tests, integration tests, build, and framework-specific smoke tests. Do not add Playwright for this skill.
4. Start the app in the mode closest to production that is practical. Prefer production build/server for final QA; use dev server only when production mode is unavailable.
5. Use `scripts/qa_chromium_termux.py doctor` to inspect Termux browser capabilities and artifact paths.
6. Use `scripts/qa_chromium_termux.py probe <url>` for repeatable HTTP, HTML, asset, cookie, accessibility, and security-header smoke checks.
7. Use `scripts/qa_chromium_termux.py open <url>` to open the app in Chromium/Android browser for visible manual verification.
8. Use `scripts/qa_chromium_termux.py viewports` to pick manual viewport targets. If a Chromium CLI binary is available, use `dump-dom` or `screenshot` for extra evidence. Treat failures as environment limits, not app failures.
9. Record findings by severity with exact reproduction steps, expected behavior, actual behavior, affected routes/viewports, artifact paths, and verification status.

## Termux Rules

- Do not install or invoke Playwright for QA when this skill is active.
- Prefer `termux-open-url` for launching the visible Android browser.
- If `termux-open-url` is missing, try Android Activity Manager with `am start -a android.intent.action.VIEW -d <url>`.
- If a local Chromium CLI exists, use it opportunistically for `--headless --dump-dom` or screenshots.
- Save generated screenshots under `$HOME/tmp/qa-chromium-termux/screenshots` by default. Do not use `$PREFIX/tmp` unless the user explicitly requests it.
- Keep running server sessions open until QA is complete, then stop only sessions started for the task.
- Test on `localhost` and the device LAN URL when mobile-device behavior or same-network testing matters.
- Prefer `127.0.0.1` over `localhost` when Android/browser DNS or IPv6 behavior is uncertain.
- When a server must be exposed to another device on the LAN, bind to `0.0.0.0` only for the test window and report the URL used.

## Server Selection

- For Next.js, prefer `npm run build` followed by `npm run start` or the repo's production start script. For dev fallback, use `next dev -H 0.0.0.0` when LAN access is needed.
- For Vite, prefer `npm run build` followed by `npm run preview -- --host 0.0.0.0` when available.
- For static sites, use the repo's preview command if present; otherwise a simple static server is acceptable when it does not mutate project files.
- Preserve existing user/server sessions. Only stop processes started for the QA task.

## What To Verify

Read `references/checklist.md` when doing a full QA pass. Use the short version below for every web app:

- Navigation, primary flows, empty states, loading states, error states, and auth boundaries.
- Mobile, tablet, and desktop layouts with text fitting, stable controls, no hidden critical actions, and accessible focus states.
- Forms with valid, invalid, missing, long, special-character, and duplicate input.
- API behavior for success, validation errors, unauthorized access, forbidden access, missing records, rate limits, and server errors.
- Security basics: XSS-safe rendering, CSRF-sensitive mutation routes, SQL/ORM parameterization, secure cookies, CORS, CSP, and sensitive data exposure.
- Performance basics: production build, compressed assets, cache headers, lazy loading, no obvious render-blocking regressions, and no oversized critical payload.
- Mobile-device basics: touch targets, virtual-keyboard behavior, back navigation, orientation changes, sticky headers/footers, safe-area insets, and scroll locking.

## Helper Script

Run the bundled script from the skill directory:

```bash
python scripts/qa_chromium_termux.py doctor
python scripts/qa_chromium_termux.py viewports
python scripts/qa_chromium_termux.py open http://127.0.0.1:3000
python scripts/qa_chromium_termux.py probe http://127.0.0.1:3000
python scripts/qa_chromium_termux.py probe http://127.0.0.1:3000 --strict
python scripts/qa_chromium_termux.py dump-dom http://127.0.0.1:3000 --out "$HOME/tmp/qa-chromium-termux/dom.html"
python scripts/qa_chromium_termux.py screenshot http://127.0.0.1:3000 --width 390 --height 844
python scripts/qa_chromium_termux.py screenshot http://127.0.0.1:3000 --out "$HOME/tmp/custom-page.png" --width 390 --height 844
```

See `references/chromium-termux.md` for Termux-specific setup notes, fallbacks, and limitations.

## Evidence Standard

- Prefer deterministic command output for build/test/API failures.
- Prefer screenshots or DOM dumps for rendering defects when the environment supports them.
- For manual browser findings, include route, viewport/device, account state, input data, and exact steps.
- Separate app defects from Termux/browser environment limits. A failed headless screenshot is not an app bug unless the visible browser reproduces the same defect.

## Reporting Standard

Lead with issues, ordered by severity. Include file/line references for code defects, route names for app defects, and commands used for verification. If no issues are found, state the tested surface and remaining risk explicitly.
