#!/usr/bin/env bash
# Verified independent Linux headless build. No downloads or external services.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
archive="${DOT_CHROMIUM_ARCHIVE:-$root/../renderer-runtime-cache/sparticuz-chromium-141.0.0.tgz}"
cache="${DOT_CHROMIUM_CACHE:-/tmp/dot-browser-lab/sparticuz}"
mkdir -p "$(dirname "$cache")"
verify() { (cd "$cache" && sha256sum -c --quiet "$here/sha256sums.txt" && test -x chromium) 2>/dev/null; }
exec 7>"$cache.lock"
flock 7
if ! verify; then
  test -f "$archive" || { echo 'Pinned render archive is missing; no automatic network fallback' >&2; exit 1; }
  printf '%s  %s\n' '26c4e9e00aa04ad92a2a48b8754a443341a88ac023421b2a6759504cd31228ae40f69c3a05b22e22fbf61d560c6334991b20dd40d25804f3c38367a080291ecc' "$archive" | sha512sum -c --quiet
  temp="$(mktemp -d "$(dirname "$cache")/renderer-restore.XXXXXX")"
  trap 'rm -rf "$temp"' EXIT
  tar -xzf "$archive" -C "$temp" package/bin/chromium.br package/bin/swiftshader.tar.br
  mkdir "$temp/bin"
  node --input-type=module - "$temp" <<'JS'
import fs from 'node:fs';
import zlib from 'node:zlib';
import {pipeline} from 'node:stream/promises';
const root=process.argv[2];
for(const name of ['chromium','swiftshader.tar']){
  await pipeline(fs.createReadStream(root+'/package/bin/'+name+'.br'),zlib.createBrotliDecompress(),fs.createWriteStream(root+'/bin/'+name));
}
JS
  tar -xf "$temp/bin/swiftshader.tar" -C "$temp/bin"
  chmod +x "$temp/bin/chromium"
  (cd "$temp/bin" && sha256sum -c --quiet "$here/sha256sums.txt")
  if test -e "$cache"; then mv "$cache" "$cache.invalid.$(date +%s)"; fi
  mv "$temp/bin" "$cache"
fi
verify
"$cache/chromium" --version >&2
flock -u 7
exec 7>&-
export GIVEMOTION_CHROME="$cache/chromium" GIVEMOTION_CHROME_KIND=shell GIVEMOTION_NO_GPU=1 GIVEMOTION_NO_SKILL_NOTE=1
exec "$@"
