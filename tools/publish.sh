#!/usr/bin/env bash
set -u
PROXY="${PROXY:-http://127.0.0.1:7897}"
OWNER="fyhbauyg"
NAME="ont-toolkit"
cd "$(dirname "$0")/.." || exit 1
[ -n "${GITHUB_PAT:-}" ] || { echo "GITHUB_PAT 为空"; exit 1; }

git init -b main >/dev/null 2>&1 || true
git config user.name "fyhbauyg"
git config user.email "fyhbauyg@users.noreply.github.com"
git config core.quotepath false

git add -A
if git rev-parse HEAD >/dev/null 2>&1; then
  git commit -m "chore: snapshot" >/dev/null || true
else
  git commit -q -m "feat: ont-toolkit — 27 个光猫凭据工具统一合集

- vendor/: 27 个上游仓库原样副本（owner__repo 命名，保留各自许可）
- data/index.json: 型号/家族/验证状态/入口命令目录
- tools/ont.py: list / info / search / run / probe / doctor / matrix 统一入口
- tools/sync-upstream.sh: 拉取全部上游最新提交
- _meta/: upstreams.txt、shas.txt、manifest.json、NOTICE 生成脚本"
fi
echo "commit: $(git rev-parse --short HEAD)  文件数: $(git ls-files | wc -l)"

code=$(curl -x "$PROXY" -s -o /tmp/repo.json -w "%{http_code}" -X POST \
  -H "Authorization: Bearer $GITHUB_PAT" \
  -H "Accept: application/vnd.github+json" \
  -d '{"name":"ont-toolkit","private":true,"description":"27 个光猫（ONT/天翼网关）超管密码提取工具的统一合集：vendor 原样保留 + ont.py 调度 + 型号验证矩阵"}' \
  "https://api.github.com/user/repos")
echo "create repo HTTP $code"
head -c 200 /tmp/repo.json; echo

git remote remove origin >/dev/null 2>&1 || true
git remote add origin "https://x-access-token:$GITHUB_PAT@github.com/$OWNER/$NAME.git"
git -c "http.proxy=$PROXY" -c http.postBuffer=524288000 -c http.version=HTTP/1.1 push -u origin main 2>&1 | tail -5
git remote set-url origin "https://github.com/$OWNER/$NAME.git"
echo "=== remote ==="; git remote -v; git log --oneline -1
