#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p tools/givemotion tools/three .cache/npm .cache/givemotion
fetch_package(){ local d=$1 pkg=$2 expected=$3 base=$4; (cd "$d"; npm pack "$pkg" --ignore-scripts --cache ../../.cache/npm --silent; echo "$expected  $base" | sha256sum -c -; tar -xzf "$base"); }
fetch_package tools/givemotion givemotion@0.1.9 b1a949b19fd5dcc86a83b81ca3cd4dea2ca76ee851770168d529170af7a5ce7f givemotion-0.1.9.tgz
fetch_package tools/three three@0.184.0 5c8c75278504ff31cedcd736e043b06c18f2cbf220ad7f85fbfaa1a08d3b3626 three-0.184.0.tgz
export GIVEMOTION_CACHE="${GIVEMOTION_CACHE:-$PWD/.cache/givemotion}"
if [[ "${1:-}" == "--install-chrome" ]]; then node tools/givemotion/package/src/cli.js install; fi
node tools/givemotion/package/src/cli.js doctor
