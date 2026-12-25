#!/usr/bin/env bash
# Assemble le tutoriel et le publie sur la branche gh-pages (GitHub Pages).
#   scripts/publish-site.sh            assembler et publier
#   scripts/publish-site.sh --local    assembler seulement, dans site/dist
set -euo pipefail
cd "$(dirname "$0")/.."
python3 site/build.py
[[ ${1:-} == --local ]] && exit
# La branche ne contient que le résultat : son historique est remplacé à chaque publication.
index=$(mktemp -u)
trap 'rm -f "$index"' EXIT
GIT_INDEX_FILE=$index git --work-tree=site/dist add -A -f .
tree=$(GIT_INDEX_FILE=$index git write-tree)
commit=$(git commit-tree "$tree" -m "Publication du tutoriel ($(git rev-parse --short HEAD))")
git push --force origin "$commit:refs/heads/gh-pages"
