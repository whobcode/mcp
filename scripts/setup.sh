#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CONFIG="wrangler.jsonc"
npx wrangler whoami >/dev/null 2>&1 || npx wrangler login

if grep -q '<D1_DATABASE_ID>' "$CONFIG"; then
  echo "==> Creating D1 database ikali_db"
  ID=$(npx wrangler d1 create ikali_db 2>&1 | grep -oE '[0-9a-f-]{36}' | head -1)
  [ -n "$ID" ] && sed -i.bak "s/<D1_DATABASE_ID>/$ID/" "$CONFIG" && rm -f "$CONFIG.bak" && echo "==> Wrote database_id=$ID" \
    || echo "!! Create D1 manually and paste id into $CONFIG"
fi
[ -f migrations/0001_init.sql ] && { echo "==> Applying migration"; npx wrangler d1 execute ikali_db --file=./migrations/0001_init.sql --remote || true; }
echo "==> Creating queue mcp-runs (ignore error if it exists)"; npx wrangler queues create mcp-runs || true
read -rp "Set API_KEY secret now? [y/N] " a; [[ "$a" =~ ^[Yy]$ ]] && npx wrangler secret put API_KEY || echo "  skipped API_KEY"
echo "==> Set CONTAINER_BASE_URL in $CONFIG to your runner endpoint, then: npm run deploy"
