#!/usr/bin/env bash
# Copy the public site files into one folder for publishing to Swarm or IPFS.
# Usage: scripts/make_site.sh [output-dir]   (default: snowmoon-site)
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-snowmoon-site}"
rm -rf "$out"
mkdir -p "$out"
cp -r index.html guide.html snowmoon-complete.html \
      snowmoon.epub snowmoon-color.epub snowmoon.pdf \
      html LICENSE.txt "$out"/
echo "Site folder ready: $out"
