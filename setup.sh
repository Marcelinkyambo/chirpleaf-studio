#!/bin/bash
# Prepare a fresh machine for the Chirpleaf studio. Safe to run again.
set -e; cd "$(dirname "$0")"
pip install --break-system-packages -q torch diffusers transformers accelerate soundfile cairocffi faster-whisper opencv-python-headless scipy numpy huggingface_hub
[ -f models/ace/model_index.json ] || hf download Runware/acestep-v15-turbo-diffusers --local-dir models/ace
(cd r3d && npm ci --silent && npx esbuild main.js --bundle --minify --loader:.json=json --outfile=main.min.js && npx esbuild worlds.js --bundle --minify --outfile=worlds.min.js)
mkdir -p ~/.fonts && cp art/fonts/*.ttf ~/.fonts/ && fc-cache -f >/dev/null
python3 -c "import diffusers, faster_whisper, cairocffi, cv2; print('studio ready')"; which google-chrome ffmpeg node
