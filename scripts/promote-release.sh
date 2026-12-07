#!/usr/bin/env bash
set -euo pipefail

sha="${1:?source sha required}"
[[ "$sha" =~ ^[0-9a-f]{40}$ ]]
branch=deploy/production
if git ls-remote --exit-code --heads origin "$branch" >/dev/null; then
  git fetch --no-tags origin "$branch"
  previous=( -p FETCH_HEAD )
else
  status=$?
  [[ "$status" == 2 ]]
  previous=()
fi
export GIT_INDEX_FILE
GIT_INDEX_FILE="$(mktemp)"
rm "$GIT_INDEX_FILE"
trap 'rm -f "$GIT_INDEX_FILE"' EXIT
git read-tree "$sha"
blob="$(printf 'ATLAS_RELEASE=%s\n' "$sha" | git hash-object -w --stdin)"
git update-index --add --cacheinfo "100644,$blob,infra/release.env"
tree="$(git write-tree)"
release="$(git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit-tree "$tree" "${previous[@]}" -p "$sha" -m "Producción: $sha")"
git push origin "$release:refs/heads/$branch"
