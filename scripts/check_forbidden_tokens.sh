#!/usr/bin/env bash
set -euo pipefail

# Forbidden tokens/patterns (extended regex)
FORBIDDEN='(MOCK|dev-user|127\.0\.0\.1|PLACEHOLDER_TOKEN|FAKE_|DUMMY_)'

# Exclusions
EXCLUDE_DIRS=(
  "--exclude-dir=tests"
  "--exclude-dir=examples"
  "--exclude-dir=docs"
  "--exclude=*.test.*"
  "--exclude=*.spec.*"
)

echo "🔎 Scanning for forbidden tokens..."
if grep -RInE ${EXCLUDE_DIRS[@]} -- "${FORBIDDEN}" . ; then
  cat <<'EOF'
🚫 Forbidden tokens found outside allowed paths.
Allowed: tests/, examples/, docs/, *.test.*, *.spec.*
Blocklist: MOCK, dev-user, 127.0.0.1, PLACEHOLDER_TOKEN, FAKE_, DUMMY_
EOF
  exit 1
else
  echo "✅ No forbidden tokens detected."
fi
