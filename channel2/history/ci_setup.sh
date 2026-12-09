#!/usr/bin/env bash
# GitHub Actions setup for the history engine: map data (world-atlas, topojson-client), Playwright + Chromium. Free.
set -euo pipefail
cd "$(dirname "$0")"
npm ci --no-audit --no-fund
npm install --no-save --no-audit --no-fund playwright@1.63.0
npx playwright install --with-deps chromium
fc-list | grep -qi "Inter" || echo "warning: the Inter font is not installed"
