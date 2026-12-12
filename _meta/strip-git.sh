#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/../vendor" || exit 1
: > ../_meta/shas.txt
: > ../_meta/upstreams.txt
for d in */; do
  d="${d%/}"
  if [ -d "$d/.git" ]; then
    sha=$(git -C "$d" rev-parse HEAD)
    dt=$(git -C "$d" log -1 --format=%cI)
    echo "$d $sha $dt" >> ../_meta/shas.txt
    echo "${d/__//}" >> ../_meta/upstreams.txt
  fi
done
sort ../_meta/shas.txt -o ../_meta/shas.txt
sort ../_meta/upstreams.txt -o ../_meta/upstreams.txt
find . -maxdepth 2 -name .git -type d -prune -exec rm -rf {} + 2>/dev/null
echo "git dirs left: $(find . -maxdepth 3 -name .git | wc -l)"
echo "shas recorded: $(wc -l < ../_meta/shas.txt)"
echo "size: $(du -sh . | cut -f1)"
