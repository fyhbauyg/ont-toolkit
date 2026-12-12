#!/usr/bin/env bash
set -u
PROXY=http://127.0.0.1:7897
cd "/c/Users/congge/Documents/dsh/ont-toolkit/vendor" || exit 1

# rename every dir to owner__repo using its origin URL
for d in */; do
  d="${d%/}"
  case "$d" in *__*) continue;; esac
  [ -d "$d/.git" ] || continue
  url=$(git -C "$d" remote get-url origin 2>/dev/null) || continue
  slug=$(echo "$url" | sed -E 's#.*github\.com[:/]([^/]+)/([^/.]+)(\.git)?$#\1__\2#')
  if [ "$slug" != "$d" ] && [ -n "$slug" ]; then
    if [ -e "$slug" ]; then echo "COLLIDE $d -> $slug"; else mv "$d" "$slug" && echo "RENAMED $d -> $slug"; fi
  fi
done

# clone the two that collided
for r in LXGMAX/telecomadmin Hooliby/telecomadmin; do
  o=${r%%/*}; n=${r##*/}; d="${o}__${n}"
  if [ -d "$d" ]; then echo "SKIP $d"; continue; fi
  if git -c http.proxy=$PROXY clone --depth 1 -q "https://github.com/$r.git" "$d"; then echo "OK $d"; else echo "FAIL $d"; fi
done

echo "=== now ==="
ls -1
