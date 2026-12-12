#!/usr/bin/env bash
set -u
PROXY=http://127.0.0.1:7897
ROOT="/c/Users/congge/Documents/dsh/ont-toolkit"
mkdir -p "$ROOT/vendor" "$ROOT/_meta"
cd "$ROOT/vendor" || exit 1

REPOS="
Hut-hzf/ung220z-tool
Criogaid/CMModemPasswordRetrieval
QingNetwork/FuckingHuaweiHG8321R
xiaozhuai/telecomadmin-superman
js-shi/E-140W-P_TelecomAdmin_Rel
js-shi/E-140W-P_TelecomAdmin
nu11plex/TelecomAdmin
invinciberry/tewa-modem-extractor
qiudz/zte-f7015tv3-telnet-solidify
PTCRY233/HG6143D1_KEY
gxxk-dev/telecomadmin_for_HG5143F-ONU
wuben007/hx5-9hLite
nu1lkali/fhAdmin
Guyungy/cmcc-ont-admin-password
CoiiChan/cmcc-ont-password-tool
Angelysss/G-140W-MD_Optical_modem_hacking
1660962168/ZN-H91-Super-Password
AITIAN-GH/CMModemPassword-HG6543C5
anbola/h1s3-onu-tool
arronwelch/FiberHome-HG221GS-Decoder
1138523867/china-telecom-ont-super-admin-password
qinglvsuan/TEWA-Config-Decryptor
liweisi07/ont-super-password
cagedbird-org/hg5143f-superpass
kenzok8/openwrt-ung220z
LXGMAX/telecomadmin
Hooliby/telecomadmin
"

for r in $REPOS; do
  d="${r##*/}"
  if [ -d "$d/.git" ]; then echo "SKIP  $r (exists)"; continue; fi
  if git -c http.proxy=$PROXY -c https.proxy=$PROXY clone --depth 1 -q "https://github.com/$r.git" "$d" 2>/tmp/clone_$d.err; then
    sz=$(du -sh "$d" 2>/dev/null | cut -f1)
    echo "OK    $r -> $d ($sz)"
  else
    echo "FAIL  $r :: $(head -c 200 /tmp/clone_$d.err | tr '\n' ' ')"
  fi
done
echo "=== DONE ==="
du -sh "$ROOT" 2>/dev/null
ls -1 "$ROOT/vendor" | wc -l
