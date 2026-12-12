# -*- coding: utf-8 -*-
"""从 _meta/upstreams.txt + shas.txt 重建 _meta/manifest.json（不依赖 vendor 内的 .git）"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
VEN = ROOT / "vendor"
META = ROOT / "_meta"

shas = {}
for line in (META / "shas.txt").read_text(encoding="utf-8").splitlines():
    parts = line.split()
    if len(parts) >= 3:
        shas[parts[0]] = {"commit": parts[1], "commitDate": parts[2]}

LIC_NAMES = ("LICENSE", "LICENCE", "COPYING")


def license_of(d):
    for p in sorted(d.iterdir()):
        if p.is_file() and p.name.upper().startswith(LIC_NAMES):
            head = p.read_text(encoding="utf-8", errors="replace")[:600].upper()
            if "MIT" in head:
                return "MIT", p.name
            if "GNU GENERAL PUBLIC" in head:
                return "GPL", p.name
            if "APACHE" in head:
                return "Apache-2.0", p.name
            if "CREATIVE COMMONS" in head or "BY-NC" in head:
                return "CC-BY-NC-SA", p.name
    return "", ""


out = []
for d in sorted(VEN.iterdir()):
    if not d.is_dir():
        continue
    owner, _, repo = d.name.partition("__")
    files = sorted(p.name for p in d.iterdir() if p.is_file())
    dirs = sorted(p.name for p in d.iterdir() if p.is_dir())
    lic, licfile = license_of(d)
    readme = next((f for f in files if f.lower().startswith("readme")), "")
    head = ""
    if readme:
        txt = (d / readme).read_text(encoding="utf-8", errors="replace")[:1200]
        head = re.sub(r"\s+", " ", txt)[:300]
    size = sum(p.stat().st_size for p in d.rglob("*") if p.is_file())
    out.append({
        "key": d.name, "owner": owner, "repo": repo,
        "url": "https://github.com/%s/%s" % (owner, repo),
        "commit": shas.get(d.name, {}).get("commit", "")[:12],
        "commitDate": shas.get(d.name, {}).get("commitDate", ""),
        "license": lic, "licenseFile": licfile,
        "files": files[:40], "dirs": dirs[:20],
        "readme": readme, "readmeHead": head,
        "sizeKB": int(size / 1024),
    })

(META / "manifest.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("manifest: %d repos, %d KB" % (len(out), sum(o["sizeKB"] for o in out)))
