#!/usr/bin/env bash
set -u
PROXY=http://127.0.0.1:7897
cd "$(dirname "$0")/../vendor" || exit 1
REPOS="
nature2608/SuperFH
lazyalex616/china-telecom-ont-guide
dellzou/Huawei_H1s3_H2-3_Flashing_Software_and_Tutorial
dellzou/ZTE_F7607P_Flashing_Software_and_Tutorial
dellzou/FH_HG6145D_Flashing_Software_and_Tutorial
A11waysY0U/zte_modem_scripts
ZIWaters/CMCC-AdminPWD
scpao5/telecom-su
hqh2754783158-ops/-telnet-
"
for r in $REPOS; do
  key="${r///__}"
  if [ -d "$key" ]; then echo "SKIP $key"; continue; fi
  tmp=".tmp_clone_$$"
  if git -c http.proxy=$PROXY -c https.proxy=$PROXY clone --depth 1 -q "https://github.com/$r.git" "$tmp" 2>/tmp/e.txt; then
    sha=$(git -C "$tmp" rev-parse HEAD); dt=$(git -C "$tmp" log -1 --format=%cI)
    mkdir -p "$key"
    ( cd "$tmp" && tar cf - --exclude=.git . ) | ( cd "$key" && tar xf - )
    rm -rf "$tmp"
    grep -v "^$key " ../_meta/shas.txt > ../_meta/shas.tmp || true
    mv ../_meta/shas.tmp ../_meta/shas.txt
    echo "$key $sha $dt" >> ../_meta/shas.txt
    grep -qxF "$r" ../_meta/upstreams.txt || echo "$r" >> ../_meta/upstreams.txt
    echo "OK   $key  ${sha:0:8}"
  else
    echo "FAIL $r :: $(head -c 120 /tmp/e.txt | tr '\n' ' ')"
    rm -rf "$tmp"
  fi
done
sort ../_meta/shas.txt -o ../_meta/shas.txt
sort ../_meta/upstreams.txt -o ../_meta/upstreams.txt
echo "vendor dirs: $(ls -d */ | wc -l)"
