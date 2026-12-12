# -*- coding: utf-8 -*-
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
m = {x["key"]: x for x in json.load(open(ROOT/"_meta"/"manifest.json", encoding="utf-8"))}
new = ["nature2608__SuperFH","lazyalex616__china-telecom-ont-guide",
       "dellzou__Huawei_H1s3_H2-3_Flashing_Software_and_Tutorial",
       "dellzou__ZTE_F7607P_Flashing_Software_and_Tutorial",
       "dellzou__FH_HG6145D_Flashing_Software_and_Tutorial",
       "A11waysY0U__zte_modem_scripts","ZIWaters__CMCC-AdminPWD",
       "scpao5__telecom-su","hqh2754783158-ops__-telnet-"]
for k in new:
    x = m[k]
    print("##", k, "|", x["license"] or "NONE", "|", x["sizeKB"], "KB")
    print("   files:", ", ".join(x["files"][:12]))
    if x["dirs"]: print("   dirs:", ", ".join(x["dirs"][:10]))
    print("   head:", x["readmeHead"][:230])
    print()

print("=== 最大文件 top 8 ===")
big = []
for p in (ROOT/"vendor").rglob("*"):
    if p.is_file() and ".git" not in p.parts:
        big.append((p.stat().st_size, str(p.relative_to(ROOT))))
big.sort(reverse=True)
for s, p in big[:8]:
    print("%8.1f MB  %s" % (s/1048576, p))
