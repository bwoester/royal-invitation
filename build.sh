#!/bin/sh
set -eu
cd "$(dirname "$0")"
target=dist/royal-invitation
mkdir -p "$target"
# Only publish the current source tree, even after removing a scene or asset.
find "$target" -mindepth 1 -delete
cp -R site/. "$target/"
