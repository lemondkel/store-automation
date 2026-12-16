#!/bin/bash
# Publish a privacy policy to https://lemondkel.github.io/<slug>-policy/
# Usage: publish-privacy.sh <slug> <directory-with-index.html-and-privacy.html>
set -euo pipefail
slug="${1:?slug}"
dir="${2:?directory}"
repo="lemondkel/${slug}-policy"
if ! gh repo view "$repo" >/dev/null 2>&1; then
  gh repo create "$repo" --public --description "${slug} 개인정보처리방침" --add-readme=false
fi
remote="https://github.com/${repo}.git"
git -C "$dir" init -b main
git -C "$dir" config user.name "lemondkel"
git -C "$dir" config user.email "leedjlee@naver.com"
git -C "$dir" add index.html privacy.html
if ! git -C "$dir" diff --cached --quiet; then
  git -C "$dir" commit -m "Publish ${slug} privacy policy"
fi
git -C "$dir" remote remove origin >/dev/null 2>&1 || true
git -C "$dir" remote add origin "$remote"
git -C "$dir" push -u origin HEAD:main
if ! gh api "repos/${repo}/pages" >/dev/null 2>&1; then
  gh api --method POST "repos/${repo}/pages" --input - <<'JSON'
{"source":{"branch":"main","path":"/"}}
JSON
fi
echo "https://lemondkel.github.io/${slug}-policy/"
