#!/usr/bin/env bash
set -euo pipefail
repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
episode=${1:?Usage: run.sh EPISODE_ID NEW_PREVIEW_NAME [START_SECONDS]}
preview_name=${2:?Choose a new directory name under assets/previews}
start_seconds=${3:-56.56666666666667}
[[ "$episode" =~ ^ep-[a-z0-9]+$ ]] || { echo 'Invalid episode ID' >&2; exit 1; }
[[ "$preview_name" =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'Use a simple preview directory name' >&2; exit 1; }
[[ "$start_seconds" =~ ^[0-9]+([.][0-9]+)?$ ]] || { echo 'Start must be a nonnegative number of seconds' >&2; exit 1; }
[[ ! -e "$repo_root/assets/previews/$preview_name" ]] || { echo 'Preview directory already exists' >&2; exit 1; }
mkdir -p "$repo_root/assets/previews"
mounts=(--rm --network none --user "$(id -u):$(id -g)" -e PYTHONDONTWRITEBYTECODE=1
  -v "$repo_root/video-editor-service:/editor:ro"
  -v "$repo_root/prototypes/host-motion:/prototype:ro"
  -v "$repo_root/assets:/data:ro"
  -v "$repo_root/assets/previews:/proof")
docker run "${mounts[@]}" sfe-host-motion-proof python3 /prototype/prepare.py "$episode" "/proof/$preview_name" --start "$start_seconds"
docker run "${mounts[@]}" sfe-host-motion-proof node /prototype/check-motion.mjs "/proof/$preview_name"
docker run "${mounts[@]}" sfe-host-motion-proof node /prototype/render.mjs "/proof/$preview_name"
docker run "${mounts[@]}" sfe-host-motion-proof python3 /prototype/finish.py "/proof/$preview_name"
echo "Open $repo_root/assets/previews/$preview_name/review.html"
