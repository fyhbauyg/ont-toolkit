# -*- coding: utf-8 -*-
"""从 _meta/manifest.json 生成 NOTICE.md（上游版权与许可证清单）"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
man = json.loads((ROOT / "_meta" / "manifest.json").read_text(encoding="utf-8"))
idx = json.loads((ROOT / "data" / "index.json").read_text(encoding="utf-8"))
by_key = {t["key"]: t for t in idx["tools"]}

L = []
L.append("# NOTICE — 上游版权与许可证")
L.append("")
L.append("本仓库 vendor/ 下每个目录都是对应上游项目的完整副本，版权归原作者所有。")
L.append("目录名格式 <owner>__<repo>；许可证以各目录内的 LICENSE 文件为准（无文件即无明示许可）。")
L.append("")
L.append("## 清单")
L.append("")
L.append("| KEY | 上游 | Commit | 许可证 | 状态 |")
L.append("|---|---|---|---|---|")
for r in sorted(man, key=lambda x: x["key"]):
    t = by_key.get(r["key"], {})
    L.append("| `%s` | [%s/%s](https://github.com/%s/%s) | `%s` | %s | %s |" % (
        r["key"], r["owner"], r["repo"], r["owner"], r["repo"], r["commit"],
        r["license"] or "NO LICENSE FILE", t.get("status", "-")))
L.append("")
L.append("## 分类统计")
L.append("")
mit = [r["key"] for r in man if r["license"] == "MIT"]
nc = [r["key"] for r in man if "NC" in (r["license"] or "")]
none = [r["key"] for r in man if not r["license"]]
L.append("- MIT（%d）：%s" % (len(mit), ", ".join("`%s`" % k for k in mit)))
L.append("- CC-BY-NC-SA（%d）：%s" % (len(nc), ", ".join("`%s`" % k for k in nc)))
L.append("- 无 LICENSE 文件（%d）：%s" % (len(none), ", ".join("`%s`" % k for k in none)))
L.append("")
L.append("## 本仓库自有部分")
L.append("")
L.append("tools/ont.py、tools/sync-upstream.sh、_meta/*、data/index.json、README.md、NOTICE.md")
L.append("由本仓库作者编写，MIT，见 LICENSE。")
L.append("")
(ROOT / "NOTICE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("NOTICE.md 写入完成，%d 个上游" % len(man))
