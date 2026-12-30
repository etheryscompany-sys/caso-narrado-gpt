#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if command -v python3 >/dev/null 2>&1; then
    exec python3 scripts/cn.py "$@"
fi
if [ -x .cn132/python/bin/python3.11 ]; then
    exec .cn132/python/bin/python3.11 scripts/cn.py "$@"
fi
echo '5f30d27b1b62ad31d6a229d8da25a8d331fecde5ee64f8aef0ed53be0dadd0a3  offline/python.tar.gz' | sha256sum -c -
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
tar -xzf offline/python.tar.gz -C "$base"
"$base/python/bin/python3.11" scripts/cn.py "$@"
