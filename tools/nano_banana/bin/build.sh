#!/bin/sh
# Rebuild the native helper (clicks, keys, clipboard, screen text recognition).
set -e
cd "$(dirname "$0")"
tmp=$(mktemp -d ./.build.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
swiftc -O cuaa.swift -o "$tmp/cuaa"
"$tmp/cuaa" >/dev/null
mv "$tmp/cuaa" cuaa
echo "built bin/cuaa"
