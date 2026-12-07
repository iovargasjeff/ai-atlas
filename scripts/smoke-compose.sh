#!/usr/bin/env bash
set -euo pipefail

curl --fail --silent --show-error http://127.0.0.1:7860/health/live
curl --fail --silent --show-error http://127.0.0.1:7860/health/ready
web_page=$(curl --fail --silent --show-error http://127.0.0.1:3000/)
grep --extended-regexp --quiet '<h1[^>]*>AI Atlas</h1>' <<< "$web_page"
cosine_distance=$(docker compose exec -T db psql -v ON_ERROR_STOP=1 -U atlas -d atlas -Atc \
  "SELECT '[1,0]'::vector <=> '[1,0]'::vector;")
test "$cosine_distance" = 0
