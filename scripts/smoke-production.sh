#!/usr/bin/env bash
set -euo pipefail

url="${1:?production URL required}"
sha="${2:?release SHA required}"
for attempt in $(seq 1 65); do
  if curl -fsS --max-time 8 "$url/api/health" 2>/dev/null |
        jq -e --arg sha "$sha" '.status == "ok" and .release == $sha and .models >= 100' >/dev/null; then
    model="$(curl -fsS --max-time 12 "$url/models/openai/gpt-1")"
    grep -F 'https://openai.com/index/language-unsupervised/' <<< "$model" >/dev/null
    home="$(curl -fsS --max-time 12 "$url/")"
    grep -F 'AI Atlas' <<< "$home" >/dev/null
    grep -F 'Producción' <<< "$home" >/dev/null
    printf 'Producción verificada: %s (%s)\n' "$url" "$sha"
    exit 0
  fi
  sleep 8
done
echo "Producción no confirmó el SHA $sha." >&2
exit 1
