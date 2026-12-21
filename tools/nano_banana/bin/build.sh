#!/bin/sh
# Rebuild the native helper (clicks, keys, clipboard, screen text recognition).
cd "$(dirname "$0")" && swiftc -O cuaa.swift -o cuaa 2>&1 | grep -v -i warning
./cuaa >/dev/null && echo "built bin/cuaa"
