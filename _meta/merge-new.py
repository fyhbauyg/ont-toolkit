# -*- coding: utf-8 -*-
import json, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parent.parent
VEN = ROOT / "vendor"
META = ROOT / "_meta"

# 1. 丢掉空仓库
empty = VEN / "hqh2754783158-ops__-telnet-"
if empty.exists():
    shutil.rmtree(empty)
for name in ("shas.txt", "upstreams.txt"):
    p = META / name
    keep = [l for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip() and "hqh2754783158" not in l and "-telnet-" not in l]
    p.write_text("\n".join(keep) + "\n", encoding="utf-8")

# 2. 合并新增目录项
new_tools = [
 {"key":"nature2608__SuperFH","family":["fiberhome"],
  "models":["烽火 HG 系列（移动/电信/联通）"],"status":"reported","lang":"C#/.NET","license":"NO-LICENSE","entry":None,
  "notes":"179 star 的烽火一键超密工具：填光猫 MAC + 选运营商，点一下取超密。需要先在能打开光猫后台的机器上跑；issues 里有成功回执。"},
 {"key":"lazyalex616__china-telecom-ont-guide","family":["other"],
  "models":["上海/浙江电信天翼网关"],"status":"docs","lang":"Markdown/Skill","license":"MIT","entry":None,
  "notes":"桥接维护实录 + Agent Skill：超密登录、只读盘点、TR-069、QoS、UPnP、防火墙、自动校时。skills/telecom-ont-maintenance/SKILL.md 可直接喂给 Agent。"},
 {"key":"dellzou__Huawei_H1s3_H2-3_Flashing_Software_and_Tutorial","family":["unionman"],
  "models":["H1s-3","H2-3"],"status":"reported","lang":"Tools/Configs","license":"NO-LICENSE","entry":None,
  "notes":"吉比特/九联 H1s-3、H2-3：开 Telnet 四条路 + 确认码工具 + 22 省配置包；仓库只放工具与存档，不含固件。"},
 {"key":"dellzou__ZTE_F7607P_Flashing_Software_and_Tutorial","family":["zte"],
  "models":["ZXHN F7607P（XG-PON 万兆）"],"status":"reported","lang":"EXE","license":"NO-LICENSE","entry":None,
  "notes":"zte_factroymode.exe / ZTelnet / ztecfg 一套，通用开 T 端口令 + 刷电信版；内核固件在 Releases（kernel_CT.bin / framework_CT.bin）。"},
 {"key":"dellzou__FH_HG6145D_Flashing_Software_and_Tutorial","family":["fiberhome"],
  "models":["HG6145D","HG6145D1"],"status":"reported","lang":"EXE","license":"NO-LICENSE","entry":None,
  "notes":"一条 GET 拼 MAC 开 Telnet → 工厂模式取超密 → 改省份；工具为内部 exe。"},
 {"key":"A11waysY0U__zte_modem_scripts","family":["zte"],
  "models":["中兴 ONU/ONT 通用"],"status":"reported","lang":"Python","license":"NO-LICENSE",
  "entry":{"cwd":".","cmd":["{py}","enable_permanent_telnet.py","--host","192.168.1.1"]},
  "extra":[{"label":"配置解密","cmd":["{py}","zte_patrina_decrypt.py"]}],
  "notes":"走中兴工厂模式协议自动取临时 Telnet 凭据，登录 root/Zte521 后固化；另一个脚本解 db_user_cfg。"},
 {"key":"ZIWaters__CMCC-AdminPWD","family":["unionman"],
  "models":["移动 HG 系列（CMCCAdmin）"],"status":"reported","lang":"Docs","license":"NO-LICENSE","entry":None,
  "notes":"最短路径备忘：两条 telnet.gch URL + 默认超密 aDm8H%MdA，直接 telnet 进去取配置。"},
 {"key":"scpao5__telecom-su","family":["tewa"],
  "models":["TEWA-709V"],"status":"reported","lang":"Shell","license":"MIT",
  "entry":{"cwd":".","cmd":["bash","su.sh"]},
  "notes":"电信天邑 TEWA-709V 全自动取 telecomadmin 超密，单脚本 su.sh。"},
]

p = ROOT / "data" / "index.json"
data = json.loads(p.read_text(encoding="utf-8"))
have = {t["key"] for t in data["tools"]}
added = 0
for t in new_tools:
    if t["key"] in have:
        continue
    data["tools"].append(t)
    added += 1
data["tools"].sort(key=lambda x: x["key"].lower())
p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("新增目录项:", added, "| 总计:", len(data["tools"]))
