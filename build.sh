#!/bin/sh
set -eu
cd "$(dirname "$0")"
target=dist/royal-invitation

# Never recurse into the input tree or follow links to other directories.
for dir in dist "$target" site site/art site/fonts site/audio; do
  test ! -L "$dir"
done
mkdir -p "$target"
find "$target" -mindepth 1 -delete
mkdir "$target/art" "$target/fonts"

publish() {
  test -f "site/$1" && test ! -L "site/$1" || exit 1
  cp "site/$1" "$target/$1"
}

for file in index.html album.css album.js signature.js content.js audio.js; do
  publish "$file"
done
for file in bow.webp corner.svg crown.svg flower.webp heart.svg key.svg pine.webp \
            seal.webp sky.webp swan.svg texture.webp twig.webp; do
  publish "art/$file"
done
for file in caveat-LICENSE.txt crimson-pro-LICENSE.txt great-vibes-LICENSE.txt \
            caveat-latin-600-normal.woff2 crimson-pro-latin-400-normal.woff2 \
            crimson-pro-latin-600-normal.woff2 great-vibes-latin-400-normal.woff2; do
  publish "fonts/$file"
done

# Reject missing or obviously misnamed artifacts. Only the browser has the
# key and can verify the authentication tag.
test ! -L site/album.bin
test "$(head -c 4 site/album.bin)" = RIA1
test "$(wc -c < site/album.bin)" -gt 32
publish album.bin

for cue in music seal page fold key; do
  for format in mp3 ogg wav; do
    file="audio/$cue.$format"
    if [ -s "site/$file" ]; then
      mkdir -p "$target/audio"
      publish "$file"
      printf "sounds.%s = './%s'\n" "$cue" "$file" >> "$target/audio.js"
      break
    fi
  done
done
