# -*- coding: utf-8 -*-
"""把误建成 vendor/<owner>/<repo> 的嵌套目录改成 vendor/<owner>__<repo>"""
import pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
VEN = ROOT / "vendor"
META = ROOT / "_meta"

moved = []

# 1. 处理嵌套：vendor/<owner>/<repo>/
for owner_dir in sorted(p for p in VEN.iterdir() if p.is_dir() and "__" not in p.name):
    inner = [p for p in owner_dir.iterdir() if p.is_dir()]
    if not inner:
        # 例如 hqh2754783158-ops/-telnet- 的 key 直接是 owner 名，内容就在里面
        continue
    for sub in inner:
        target = VEN / ("%s__%s" % (owner_dir.name, sub.name))
        if target.exists():
            print("skip existing", target.name)
            continue
        shutil.move(str(sub), str(target))
        moved.append((owner_dir.name, sub.name, target.name))
    try:
        owner_dir.rmdir()
    except OSError:
        print("残留非空目录:", owner_dir)

print("moved:", len(moved))
for m in moved:
    print("  %s/%s -> %s" % m)

# 2. 修正 shas.txt / upstreams.txt 里的 key
def fix_line(line):
    parts = line.split()
    if parts and "/" in parts[0]:
        parts[0] = parts[0].replace("/", "__", 1)
        return " ".join(parts)
    return line

for name in ("shas.txt",):
    p = META / name
    lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    p.write_text("\n".join(fix_line(l) for l in lines) + "\n", encoding="utf-8")

# 3. upstreams.txt 保持 owner/repo 形式，确保不重复
p = META / "upstreams.txt"
ups = sorted({l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()})
p.write_text("\n".join(ups) + "\n", encoding="utf-8")

dirs = sorted(p.name for p in VEN.iterdir() if p.is_dir())
print("vendor dirs:", len(dirs))
print(", ".join(dirs[-12:]))
