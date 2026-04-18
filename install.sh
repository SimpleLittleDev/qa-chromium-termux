#!/usr/bin/env sh
set -eu

SKILL_NAME="qa-chromium-termux"
REPO_URL="${QA_CHROMIUM_TERMUX_REPO_URL:-https://github.com/SimpleLittleDev/qa-chromium-termux.git}"
INSTALL_ROOT="${CODEX_HOME:-$HOME/.codex}/skills"
INSTALL_DIR="$INSTALL_ROOT/$SKILL_NAME"
BASE_TMP="${TMPDIR:-$HOME/tmp}"
TMP_DIR="$BASE_TMP/$SKILL_NAME-install-$$"

need_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

cleanup() {
  rm -rf "$TMP_DIR"
}

trap cleanup EXIT INT TERM

need_cmd git
need_cmd python

mkdir -p "$INSTALL_ROOT" "$BASE_TMP"
git clone --depth 1 "$REPO_URL" "$TMP_DIR"

rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"

cp -R "$TMP_DIR/SKILL.md" "$INSTALL_DIR/"
cp -R "$TMP_DIR/scripts" "$INSTALL_DIR/"
cp -R "$TMP_DIR/references" "$INSTALL_DIR/"
if [ -d "$TMP_DIR/agents" ]; then
  cp -R "$TMP_DIR/agents" "$INSTALL_DIR/"
fi

find "$INSTALL_DIR" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$INSTALL_DIR/scripts" -type f -name "*.py" -exec chmod +x {} +

python "$INSTALL_DIR/scripts/qa_chromium_termux.py" doctor >/dev/null 2>&1 || true

echo "Installed $SKILL_NAME to $INSTALL_DIR"
echo "Use it from Codex as: \$qa-chromium-termux"
