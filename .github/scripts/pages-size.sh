#!/usr/bin/env bash
# Warn when the site is over the size limit of GitHub Pages, whose deployments then time out.
#
# Usage: pages-size.sh CHECKOUT
#   CHECKOUT  local checkout of the gh-pages branch
set -euo pipefail

# GitHub Pages measures the compressed archive of the site
max_size=1000000000
size=$(tar -c --exclude=.git -C "$1" . | gzip | wc -c)
echo "The site is about $((size / 1000000)) MB compressed"
if ((size > max_size)); then
    echo "::warning title=GitHub Pages size::The site is about $((size / 1000000)) MB compressed, over the 1 GB limit of GitHub Pages, so its deployments may time out. Previews of pull requests take most of the space."
fi
