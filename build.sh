#!/bin/sh
set -eu
cd "$(dirname "$0")"
target=dist/royal-invitation
mkdir -p "$target"
# Only publish the current source tree, even after removing a scene or asset.
find "$target" -mindepth 1 -delete
cp -R site/. "$target/"

# Keep the original site usable without a build. Only declare existing audio
# files in the published module, with a deterministic format preference.
for cue in music seal page key; do
  for format in mp3 ogg wav; do
    file="audio/$cue.$format"
    if [ -s "$target/$file" ]; then
      printf "sounds.%s = './%s'\n" "$cue" "$file" >> "$target/audio.js"
      break
    fi
  done
done
