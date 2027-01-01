#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

rm -rf _site
mkdir -p _site

tar --exclude='.git' \
    --exclude='.github' \
    --exclude='_site' \
    --exclude='research' \
    --exclude='scripts' \
    --exclude='templates' \
    --exclude='scratch' \
    --exclude='distribution_packages' \
    --exclude='emuqi' \
    --exclude='PROJECT_EXECUTION_MANUAL.md' \
    --exclude='GEO_SEO_AI_CONTENT_STANDARD.md' \
    --exclude='DESIGN.md' \
    --exclude='README.md' \
    --exclude='LICENSE' \
    --exclude='.gitignore' \
    --exclude='.gemini-task' \
    --exclude='CONTRIBUTING.md' \
    --exclude='.DS_Store' \
    --exclude='.htaccess' \
    --exclude='wrangler.jsonc' \
    -cf - . | tar -xf - -C _site

# Remove physical meta-refresh stub HTML files that have 301 rules in _redirects
# so Cloudflare Pages serves native HTTP 301 instead of 200 static stub HTML.
STUBS=(
  "_site/blog-list-hydrogen-health.html"
  "_site/solid-state-hydrogen-vs-pem-electrolysis-zh.html"
  "_site/hub.html"
  "_site/h2-wellness-hub/resources.html"
  "_site/h2-wellness-hub/zh/resources.html"
  "_site/zh/h2-wellness-hub/index.html"
  "_site/blog/hydrogen-ten-questions-video-series.html"
  "_site/blog/solid-state-hydrogen-foot-spa-consumables.html"
  "_site/blog/solid-state-hydrogen-facial-steamer-upgrade.html"
  "_site/blog/hydrogen-water-plant-protein-green-modification.html"
  "_site/blog/hydrogen-water-technology-comparison.html"
  "_site/blog/gary-brecka-hydrogen-water-solid-state-breakthrough.html"
  "_site/blog/sac-tc621-national-antimicrobial-standard-committee.html"
  "_site/blog/antimicrobial-ceramic-balls-home-appliances-icr-technology.html"
  "_site/blog/hydrogen-industry-standardization-metrology-quality-symposium.html"
  "_site/blog/hydrogen-infused-membrane-dressings-womens-health.html"
  "_site/blog/hydrogen-patch-opportunity.html"
)
for f in "${STUBS[@]}"; do
  rm -f "$f"
done

# Sanity assertions
test -f _site/index.html
test -f _site/zh/index.html
test -f _site/_redirects
test -f _site/_headers
test ! -d _site/research
test ! -d _site/scripts
test ! -d _site/templates
test ! -d _site/scratch
test ! -d _site/.gemini-task
test ! -f _site/CONTRIBUTING.md

# Enforce Cloudflare Pages 25 MiB (26,214,400 byte) per-file limit
OVERSIZE="$(find _site -type f -size +26214400c)"
if [[ -n "$OVERSIZE" ]]; then
  echo "ERROR: File(s) exceed Cloudflare Pages 25 MiB limit:" >&2
  echo "$OVERSIZE" >&2
  exit 1
fi

echo "Cloudflare Pages _site/ build verified cleanly."
