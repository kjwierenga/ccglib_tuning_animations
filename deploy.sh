#!/usr/bin/env bash
# Publish site/ to GitHub Pages.
#
#   ./render.sh --no-render   # first, make the website in site/
#   ./deploy.sh
#
# The script puts the contents of site/ in one new commit on the gh-pages
# branch and force-pushes that branch to the origin remote. GitHub Pages
# serves the branch. Each deploy replaces the old commit, so old videos do
# not stay in the history of the repository.
set -euo pipefail

cd "$(dirname "$0")"

REMOTE_URL=$(git remote get-url origin)

for f in site/index.html site/making-of.html site/style.css; do
  if [[ ! -f "$f" ]]; then
    echo "error: $f not found (run ./render.sh --no-render first)" >&2
    exit 1
  fi
done
if ! compgen -G "site/videos/*.mp4" > /dev/null; then
  echo "error: no videos in site/videos (run ./render.sh first)" >&2
  exit 1
fi

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

cp -R site/. "$TMP"
# Tell GitHub Pages not to process the files with Jekyll.
touch "$TMP/.nojekyll"

SOURCE=$(git rev-parse --short HEAD)
git -C "$TMP" init -q -b gh-pages
git -C "$TMP" add -A
git -C "$TMP" commit -q -m "Publish the website from $SOURCE"
git -C "$TMP" push -q --force "$REMOTE_URL" gh-pages

echo "==> pushed site/ to gh-pages (from $SOURCE)"
