#!/bin/sh
# Run once on a new checkout. Subsequent runs verify the cached model files.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p assets/models/voices assets/episodes assets/audio/episodes assets/videos assets/planner
model=assets/models/qwen3-4b-instruct.gguf
digest=85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9
if [ ! -e "$model" ]; then
    curl -fLSs --retry 3 --max-time 1800 -o "$model.part" \
      "https://registry.ollama.ai/v2/library/qwen3/blobs/sha256:$digest"
    echo "$digest  $model.part" | sha256sum -c -
    mv -n "$model.part" "$model"
else
    echo "$digest  $model" | sha256sum -c -
fi
python3 tools/cafe/fetch_voices.py assets/models/voices
