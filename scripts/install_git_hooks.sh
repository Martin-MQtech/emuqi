#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOOK_PATH="${REPO_ROOT}/.git/hooks/pre-push"

cat > "${HOOK_PATH}" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "${REPO_ROOT}"
echo "[pre-push] Running unified production gate suite..."
python3 scripts/run_all_gates.py
EOF

chmod +x "${HOOK_PATH}"
echo "Installed executable pre-push hook at ${HOOK_PATH}"
