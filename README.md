# qa-chromium-termux

Codex skill for QA and browser testing web applications on Android Termux without Playwright. It uses existing project checks first, then Chromium or the Android browser, HTTP probes, responsive checks, and security/performance smoke checks.

## Install

Run:

```sh
curl -fsSL https://raw.githubusercontent.com/SimpleLittleDev/qa-chromium-termux/main/install.sh | sh
```

The installer places the skill at:

```text
~/.codex/skills/qa-chromium-termux
```

If `CODEX_HOME` is set, it installs to:

```text
$CODEX_HOME/skills/qa-chromium-termux
```

## Requirements

- Termux
- `git`
- `python`
- Optional: Termux:API for `termux-open-url`
- Optional: a Chromium-compatible browser or Android browser

Install basics in Termux:

```sh
pkg update
pkg install git python
```

## Verify

After installation:

```sh
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py doctor
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py viewports
```

## Usage

In Codex, invoke the skill with:

```text
$qa-chromium-termux
```

Common helper commands:

```sh
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py doctor
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py probe http://127.0.0.1:3000
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py open http://127.0.0.1:3000
python ~/.codex/skills/qa-chromium-termux/scripts/qa_chromium_termux.py screenshot http://127.0.0.1:3000 --width 390 --height 844
```

Screenshots default to:

```text
~/tmp/qa-chromium-termux/screenshots
```

## Reinstall Or Update

Run the same install command again:

```sh
curl -fsSL https://raw.githubusercontent.com/SimpleLittleDev/qa-chromium-termux/main/install.sh | sh
```

The installer replaces the existing skill directory.
