#!/usr/bin/env bash
# 把 vendor/ 下全部上游拉到最新提交（vendor 是纯文件副本，不含 .git）
# 用法: PROXY=http://127.0.0.1:7897 bash tools/sync-upstream.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROXY="${PROXY:-}"
cd "$ROOT" || exit 1
[ -f _meta/upstreams.txt ] || { echo "缺少 _meta/upstreams.txt"; exit 1; }

GIT=(git)
if [ -n "$PROXY" ]; then GIT+=(-c "http.proxy=$PROXY" -c "https.proxy=$PROXY"); fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

ok=0; fail=0
cp _meta/shas.txt "$TMP/shas.new"
: > "$TMP/shas.new"

while read -r repo; do
  [ -n "$repo" ] || continue
  key="${repo///__}"
  echo "== $repo"
  if ! "${GIT[@]}" clone --depth 1 -q "https://github.com/$repo.git" "$TMP/$key" 2>/dev/null; then
    echo "   FAIL clone"
    fail=$((fail+1)); continue
  fi
  sha=$("${GIT[@]}" -C "$TMP/$key" rev-parse HEAD)
  dt=$("${GIT[@]}" -C "$TMP/$key" log -1 --format=%cI)
  rm -rf "vendor/$key"
  mkdir -p "vendor/$key"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude '.git' "$TMP/$key/" "vendor/$key/"
  else
    ( cd "$TMP/$key" && tar cf - --exclude=.git . ) | ( cd "vendor/$key" && tar xf - )
  fi
  rm -rf "$TMP/$key"
  echo "$key $sha $dt" >> "$TMP/shas.new"
  echo "   OK ${sha:0:8}"
  ok=$((ok+1))
done < _meta/upstreams.txt

sort "$TMP/shas.new" -o _meta/shas.txt
echo "---- 更新 $ok 个，失败 $fail 个 ----"
python _meta/gen_manifest.py
