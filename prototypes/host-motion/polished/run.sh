#!/usr/bin/env bash
set -euo pipefail
repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)
preview_name=${1:?Usage: polished/run.sh NEW_PREVIEW_NAME [SOURCE_PROOF_NAME]}
source_name=${2:-host-motion-cafe-20261219-a}
for value in "$preview_name" "$source_name"; do
  [[ "$value" =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'Use a simple preview folder name' >&2; exit 1; }
done
[[ ! -e "$repo_root/assets/previews/$preview_name" ]] || { echo 'Preview already exists' >&2; exit 1; }
mounts=(--rm --network none --user "$(id -u):$(id -g)"
  -v "$repo_root/prototypes/host-motion:/prototype:ro"
  -v "$repo_root/assets:/data:ro"
  -v "$repo_root/assets/previews:/proof")
docker run "${mounts[@]}" sfe-host-motion-proof node --test /prototype/polished/rig.test.mjs
docker run "${mounts[@]}" sfe-host-motion-proof python3 /prototype/polished/prepare.py \
  "/data/previews/$source_name" /data/previews/polished-animation-assets-20261219 \
  /data/previews/character-art-polish-20261219/polished-character-concept.png "/proof/$preview_name"
docker run "${mounts[@]}" sfe-host-motion-proof node /prototype/polished/render.mjs "/proof/$preview_name"
docker run "${mounts[@]}" sfe-host-motion-proof python3 /prototype/polished/finish.py "/proof/$preview_name"
echo "Open $repo_root/assets/previews/$preview_name/review.html"
