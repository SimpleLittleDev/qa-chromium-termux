# Chromium On Termux

## Preferred Browser Launch

Use `termux-open-url <url>` when available. It opens the Android default browser and works well for visible manual QA on a real phone.

If `termux-open-url` is unavailable, use:

```bash
am start -a android.intent.action.VIEW -d http://127.0.0.1:3000
```

If a specific browser package is needed, pass the package name to the helper:

```bash
python scripts/qa_chromium_termux.py open http://127.0.0.1:3000 --package com.android.chrome
```

## Chromium CLI

Some Termux setups provide a Chromium binary through X11 or custom packages. Detect it with:

```bash
python scripts/qa_chromium_termux.py doctor
```

When available, use CLI Chromium for:

```bash
python scripts/qa_chromium_termux.py dump-dom http://127.0.0.1:3000 --out "$HOME/tmp/qa-chromium-termux/dom.html"
python scripts/qa_chromium_termux.py screenshot http://127.0.0.1:3000 --width 390 --height 844
```

Headless Chromium may fail on Android/Termux because of package, display, sandbox, GPU, or shared-memory constraints. Treat that as an environment limitation and continue with visible browser QA plus HTTP probes.

Generated screenshots default to `$HOME/tmp/qa-chromium-termux/screenshots`. This keeps QA artifacts in the Termux home tree instead of `$PREFIX/tmp` under `usr`.

## Viewport Targets

Use the helper to list standard targets:

```bash
python scripts/qa_chromium_termux.py viewports
```

Default manual/screenshot targets:

- `mobile-narrow`: 390x844
- `mobile-large`: 430x932
- `tablet`: 768x1024
- `laptop`: 1366x768
- `desktop-wide`: 1440x900

Use product-specific dimensions when they matter more than the defaults.

## Local Server URLs

Use loopback first:

```bash
http://127.0.0.1:3000
```

When testing from another device or browser context, bind the server to all interfaces and use the phone LAN IP:

```bash
hostname -I
npm run dev -- --host 0.0.0.0
```

Use the framework's correct host flag. For Next.js, prefer `next dev -H 0.0.0.0`; for Vite, prefer `vite --host 0.0.0.0`.

Prefer `127.0.0.1` over `localhost` when Android browser behavior is uncertain. For production previews, use the project command first:

```bash
npm run build
npm run start
```

For Vite-style apps, prefer:

```bash
npm run build
npm run preview -- --host 0.0.0.0
```

## Practical Limits

- This skill replaces Playwright-driven browser automation, not project unit tests.
- Use existing Jest, Vitest, Node test runner, Cypress, framework tests, lint, typecheck, and build scripts when present.
- Use manual Chromium passes for rendering, interaction, responsive behavior, touch behavior, visual polish, and real-device performance.
- Use the helper probe for fast repeatable HTTP/security smoke checks.
- Treat `probe` warnings as smoke-test signals. Confirm manually or with code inspection before filing a high-confidence bug.
- Keep QA artifacts under `$HOME/tmp/qa-chromium-termux` unless the user asks for another path.
