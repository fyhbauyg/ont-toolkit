#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ONT Toolkit 统一入口

27 个上游光猫凭据工具的总调度器。上游仓库保持原样不动（vendor/<owner>__<repo>/），
同步上游时不会和自己的改动冲突。

用法
  python tools/ont.py list [--family zte] [--status verified] [--lang python]
  python tools/ont.py info <key>
  python tools/ont.py search <关键词>
  python tools/ont.py run <key> [-- 上游参数...]
  python tools/ont.py probe 192.168.1.1 [--port 8080]
  python tools/ont.py doctor
  python tools/ont.py matrix [--write]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "data" / "index.json"
VENDOR = ROOT / "vendor"
README = ROOT / "README.md"

STATUS_LABEL = {
    "verified": "VERIFIED",
    "reported": "REPORTED",
    "unverified": "UNVERIFIED",
    "docs": "DOCS-ONLY",
}


def load():
    with INDEX.open(encoding="utf-8") as fh:
        return json.load(fh)


def tools_of(data):
    return data["tools"]


def find(data, key):
    key = key.strip()
    for t in tools_of(data):
        if t["key"] == key:
            return t
    hits = [t for t in tools_of(data) if key.lower() in t["key"].lower()]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise SystemExit("未找到工具: %s（用 list 或 search 看看）" % key)
    raise SystemExit("关键词命中多个，请写全 key:\n  " + "\n  ".join(h["key"] for h in hits))


def entry_of(t):
    if not t.get("entry"):
        return None, None
    cwd = (VENDOR / t["key"] / t["entry"].get("cwd", ".")).resolve()
    cmd = [sys.executable if c == "{py}" else c for c in t["entry"]["cmd"]]
    return cwd, cmd


def cmd_list(args):
    rows = tools_of(load())
    if args.family:
        rows = [t for t in rows if args.family in t["family"]]
    if args.status:
        rows = [t for t in rows if t["status"] == args.status]
    if args.lang:
        rows = [t for t in rows if args.lang.lower() in t["lang"].lower()]
    w = max([len(t["key"]) for t in rows] + [12])
    print("%-*s  %-10s  %-24s  %s" % (w, "KEY", "STATUS", "FAMILY", "MODELS"))
    print("-" * (w + 64))
    for t in rows:
        print("%-*s  %-10s  %-24s  %s" % (
            w, t["key"], STATUS_LABEL.get(t["status"], t["status"]),
            ",".join(t["family"]), ", ".join(t.get("models", [])[:4])))
    print("")
    print("共 %d 个工具；详情: python tools/ont.py info <key>" % len(rows))


def cmd_info(args):
    t = find(load(), args.key)
    owner, repo = t["key"].split("__", 1)
    print("key      :", t["key"])
    print("upstream : https://github.com/%s/%s" % (owner, repo))
    print("family   :", ", ".join(t["family"]))
    print("models   :", ", ".join(t.get("models", [])) or "-")
    line = "status   : " + STATUS_LABEL.get(t["status"], t["status"])
    if t.get("verifiedModels"):
        line += "（真机验证: " + ", ".join(t["verifiedModels"]) + "）"
    print(line)
    print("lang     : %s | license: %s" % (t["lang"], t["license"]))
    if t.get("archived"):
        print("archived : 上游已归档停维护")
    if t.get("needs"):
        print("needs    :", t["needs"])
    print("notes    :", t.get("notes", "-"))
    cwd, cmd = entry_of(t)
    if cmd:
        print("run      : python tools/ont.py run", t["key"])
        print("  实际执行: cd %s && %s" % (cwd, " ".join(cmd)))
    else:
        print("run      : 无自动入口（纯文档或需手动步骤），看上游 README")
    for e in t.get("extra", []):
        real = [sys.executable if c == "{py}" else c for c in e["cmd"]]
        print("  [%s] %s" % (e["label"], " ".join(real)))


def cmd_search(args):
    kw = args.keyword.lower()
    hits = []
    for t in tools_of(load()):
        blob = " ".join([t["key"], " ".join(t["family"]), " ".join(t.get("models", [])),
                         t.get("notes", ""), t["lang"]]).lower()
        if kw in blob:
            hits.append(t)
    if not hits:
        print("无命中:", args.keyword)
        return 1
    for t in hits:
        print("%-56s %-10s %s" % (t["key"], STATUS_LABEL.get(t["status"], t["status"]),
                                  ", ".join(t.get("models", [])[:3]) or "-"))
    return 0


def cmd_run(args):
    t = find(load(), args.key)
    cwd, cmd = entry_of(t)
    if not cmd:
        print("该工具没有自动入口。上游 README:")
        print("  %s" % (VENDOR / t["key"] / "README.md"))
        return 2
    if not cwd.exists():
        print("目录不存在:", cwd)
        return 2
    rest = list(args.rest)
    if rest and rest[0] == "--":
        rest = rest[1:]
    cmd += rest
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUTF8", "1")
    print(">> cd %s && %s" % (cwd, " ".join(cmd)))
    try:
        return subprocess.call(cmd, cwd=str(cwd), env=env)
    except FileNotFoundError as exc:
        print("启动失败:", exc)
        return 2


def cmd_probe(args):
    repo = VENDOR / "Hut-hzf__ung220z-tool"
    if not repo.exists():
        print("缺少 ung220z-tool，无法探测")
        return 2
    cmd = [sys.executable, "-m", "ontkit", "probe", "-H", args.host]
    if args.port:
        cmd += ["-p", str(args.port)]
    print(">> cd %s && %s" % (repo, " ".join(cmd)))
    return subprocess.call(cmd, cwd=str(repo))


def cmd_doctor(_args):
    bad = 0
    ok = 0
    print("python :", sys.version.split()[0])
    print("root   :", ROOT)
    dirs = [p for p in VENDOR.iterdir() if p.is_dir()] if VENDOR.exists() else []
    print("vendor :", len(dirs), "个目录")
    for t in tools_of(load()):
        d = VENDOR / t["key"]
        if not d.exists():
            print("MISSING DIR   ", t["key"])
            bad += 1
            continue
        cwd, cmd = entry_of(t)
        script = None
        if cmd:
            for part in cmd[1:]:
                if part.lower().endswith((".py", ".exe", ".bat", ".sh", ".ps1")):
                    script = part
                    break
        if script:
            target = cwd / script
            if not target.exists():
                print("MISSING ENTRY ", t["key"], "->", target)
                bad += 1
                continue
        ok += 1
    print("")
    print("入口可解析: %d 个；异常: %d 个" % (ok, bad))
    return 0 if bad == 0 else 1


def matrix_text(data):
    lines = ["| KEY | 厂商家族 | 型号 | 状态 | 语言 / 许可 |", "|---|---|---|---|---|"]
    for t in tools_of(data):
        models = ", ".join(t.get("models", [])[:4]) or "-"
        if len(t.get("models", [])) > 4:
            models += " 等"
        lines.append("| [%s](https://github.com/%s) | %s | %s | %s | %s / %s |" % (
            t["key"], t["key"].replace("__", "/"), ",".join(t["family"]), models,
            STATUS_LABEL.get(t["status"], t["status"]), t["lang"], t["license"]))
    return "\n".join(lines)


def cmd_matrix(args):
    text = matrix_text(load())
    if not args.write:
        print(text)
        return 0
    src = README.read_text(encoding="utf-8")
    start, end = "<!-- MATRIX:START -->", "<!-- MATRIX:END -->"
    if start not in src or end not in src:
        print("README 缺少 MATRIX 标记")
        return 2
    head, rest = src.split(start, 1)
    _, tail = rest.split(end, 1)
    README.write_text(head + start + "\n" + text + "\n" + end + tail, encoding="utf-8")
    print("已写回 README 矩阵")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="ont.py", description="ONT Toolkit 统一入口")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("list", help="列出所有工具")
    a.add_argument("--family")
    a.add_argument("--status", choices=sorted(STATUS_LABEL))
    a.add_argument("--lang")
    a.set_defaults(func=cmd_list)

    a = sub.add_parser("info", help="查看单个工具")
    a.add_argument("key")
    a.set_defaults(func=cmd_info)

    a = sub.add_parser("search", help="按型号/厂商/说明搜索")
    a.add_argument("keyword")
    a.set_defaults(func=cmd_search)

    a = sub.add_parser("run", help="运行某个工具，参数透传")
    a.add_argument("key")
    a.add_argument("rest", nargs=argparse.REMAINDER)
    a.set_defaults(func=cmd_run)

    a = sub.add_parser("probe", help="探测目标固件家族")
    a.add_argument("host")
    a.add_argument("--port", type=int)
    a.set_defaults(func=cmd_probe)

    a = sub.add_parser("doctor", help="自检目录与入口")
    a.set_defaults(func=cmd_doctor)

    a = sub.add_parser("matrix", help="生成/写回兼容矩阵")
    a.add_argument("--write", action="store_true")
    a.set_defaults(func=cmd_matrix)

    args = p.parse_args(argv)
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
