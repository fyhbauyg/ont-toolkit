# ONT Toolkit — 光猫凭据自查工具总汇

把散落在 GitHub 上的 27 个光猫（ONT / 天翼网关 / 智能网关）超管密码提取工具，收进同一个仓库，
加一层统一入口，按型号直接跑。个人使用的合集，不是产品。

- 覆盖：中兴 / 烽火 / 华为 / 九联·吉比特 / 天邑 / 诺基亚贝尔 / 创维 / 联通定制
- 形态：`vendor/` 原样保留上游仓库（不裁剪、不改写），`tools/ont.py` 做调度，`data/index.json` 是机器可读目录
- 更新：`bash tools/sync-upstream.sh` 一条命令把 27 个上游全部拉到最新提交

## 快速开始

```bash
# 1. 看有哪些工具、哪个是真机验证过的
python tools/ont.py list
python tools/ont.py list --family fiberhome
python tools/ont.py list --status verified

# 2. 先探固件家族，再决定走哪条引擎（只发 HTTP 请求，不改设备）
python tools/ont.py probe 192.168.1.1

# 3. 按 key 直接跑，参数透传给上游脚本
python tools/ont.py run Hut-hzf__ung220z-tool -- -i 192.168.1.1 -u user -p 贴纸密码

# 4. 自检（目录完整性、入口文件是否都在）
python tools/ont.py doctor
```

`ont.py info <key>` 会打印该工具的真实启动命令行、依赖、许可和验证状态。

## 目录结构

```
ont-toolkit/
├── README.md               # 本文
├── NOTICE.md               # 27 个上游的版权与许可证清单（自动生成）
├── LICENSE                 # 只覆盖 tools/ 与 data/ 自有胶水代码
├── data/index.json         # 工具目录：家族、型号、验证状态、入口命令、备注
├── tools/ont.py            # 统一入口：list / info / search / run / probe / doctor / matrix
├── tools/sync-upstream.sh  # 拉取全部上游最新提交
├── _meta/                  # manifest.json（各仓 commit sha）、生成脚本
└── vendor/                 # 27 个上游仓库，目录名 = <owner>__<repo>
```

`vendor/<owner>__<repo>` 的命名是为了避免同名仓库互相覆盖（历史上 `telecomadmin` 一名撞了三个仓），
同时让「这段代码是谁的、许可是什么」一眼可见。

## 兼容矩阵

状态含义：

- **VERIFIED** 上游作者在真机跑通
- **REPORTED** 有公开成功记录或社区反馈，收录方未复现
- **UNVERIFIED** 仅有代码或推测，没人报成功
- **DOCS-ONLY** 只有文档或教程，需要手工步骤

<!-- MATRIX:START -->
| KEY | 厂商家族 | 型号 | 状态 | 语言 / 许可 |
|---|---|---|---|---|
| [Hut-hzf__ung220z-tool](https://github.com/Hut-hzf/ung220z-tool) | zte,fiberhome,huawei,unionman | UNG220Z, UNG953h1-S, HG6042A1, GM232 等 | VERIFIED | Python / MIT |
| [Criogaid__CMModemPasswordRetrieval](https://github.com/Criogaid/CMModemPasswordRetrieval) | fiberhome | HG6821M, HG6042A1 | VERIFIED | Python / CC-BY-NC-SA |
| [QingNetwork__FuckingHuaweiHG8321R](https://github.com/QingNetwork/FuckingHuaweiHG8321R) | huawei | HG8321R | VERIFIED | Batch/EXE / CC-BY-NC-SA |
| [xiaozhuai__telecomadmin-superman](https://github.com/xiaozhuai/telecomadmin-superman) | alcl | E-140W-P | VERIFIED | Go / NO-LICENSE |
| [js-shi__E-140W-P_TelecomAdmin_Rel](https://github.com/js-shi/E-140W-P_TelecomAdmin_Rel) | alcl | E-140W-P | VERIFIED | EXE / NO-LICENSE |
| [js-shi__E-140W-P_TelecomAdmin](https://github.com/js-shi/E-140W-P_TelecomAdmin) | alcl | E-140W-P | UNVERIFIED | Rust / NO-LICENSE |
| [nu11plex__TelecomAdmin](https://github.com/nu11plex/TelecomAdmin) | zte | telecomadmin 通用 | UNVERIFIED | Python / NO-LICENSE |
| [invinciberry__tewa-modem-extractor](https://github.com/invinciberry/tewa-modem-extractor) | tewa | TEWA 系列 | REPORTED | Python / NO-LICENSE |
| [qiudz__zte-f7015tv3-telnet-solidify](https://github.com/qiudz/zte-f7015tv3-telnet-solidify) | zte | ZXHN F7015TV3 | VERIFIED | Python / MIT |
| [PTCRY233__HG6143D1_KEY](https://github.com/PTCRY233/HG6143D1_KEY) | fiberhome | HG6143D1 | REPORTED | Shell / NO-LICENSE |
| [gxxk-dev__telecomadmin_for_HG5143F-ONU](https://github.com/gxxk-dev/telecomadmin_for_HG5143F-ONU) | fiberhome | HG5143F（电信 V4 固件） | VERIFIED | Python / MIT |
| [wuben007__hx5-9hLite](https://github.com/wuben007/hx5-9hLite) | unionman | HX5-9hLite（移动） | REPORTED | curl / NO-LICENSE |
| [nu1lkali__fhAdmin](https://github.com/nu1lkali/fhAdmin) | fiberhome | 烽火通用 | REPORTED | Python / NO-LICENSE |
| [Guyungy__cmcc-ont-admin-password](https://github.com/Guyungy/cmcc-ont-admin-password) | unionman | 移动智能网关 / XG-PON ONU | REPORTED | Python / MIT |
| [CoiiChan__cmcc-ont-password-tool](https://github.com/CoiiChan/cmcc-ont-password-tool) | unionman | UNG133H, UNG853H, UNG153H | REPORTED | Python/C# / NO-LICENSE |
| [Angelysss__G-140W-MD_Optical_modem_hacking](https://github.com/Angelysss/G-140W-MD_Optical_modem_hacking) | alcl | G-140W-MD（移动诺基亚贝尔） | REPORTED | Docs / NO-LICENSE |
| [1660962168__ZN-H91-Super-Password](https://github.com/1660962168/ZN-H91-Super-Password) | other | ZN-H91（广西移动） | REPORTED | Python / NO-LICENSE |
| [AITIAN-GH__CMModemPassword-HG6543C5](https://github.com/AITIAN-GH/CMModemPassword-HG6543C5) | fiberhome | HG6543C5 | REPORTED | Python / CC-BY-NC-SA |
| [anbola__h1s3-onu-tool](https://github.com/anbola/h1s3-onu-tool) | unionman,zte,fiberhome,huawei | 吉比特 H1s-3, H2-3, UNG220Z 系 | VERIFIED | Python / NO-LICENSE |
| [arronwelch__FiberHome-HG221GS-Decoder](https://github.com/arronwelch/FiberHome-HG221GS-Decoder) | fiberhome | HG221GS | REPORTED | Python / NO-LICENSE |
| [1138523867__china-telecom-ont-super-admin-password](https://github.com/1138523867/china-telecom-ont-super-admin-password) | tewa | TEWA-1100G（博通 TY968xxx） | REPORTED | Python / MIT |
| [qinglvsuan__TEWA-Config-Decryptor](https://github.com/qinglvsuan/TEWA-Config-Decryptor) | tewa | TEWA-1102G | REPORTED | Python / NO-LICENSE |
| [liweisi07__ont-super-password](https://github.com/liweisi07/ont-super-password) | huawei,zte,fiberhome,unionman,alcl | HG8245, HN8145X6, 多厂商 | REPORTED | Python / NO-LICENSE |
| [cagedbird-org__hg5143f-superpass](https://github.com/cagedbird-org/hg5143f-superpass) | unionman | HG5143F（宁波移动） | REPORTED | Binary / NO-LICENSE |
| [kenzok8__openwrt-ung220z](https://github.com/kenzok8/openwrt-ung220z) | unionman | UNG220Z（OpenWrt 侧） | REPORTED | Lua/Python / MIT |
| [LXGMAX__telecomadmin](https://github.com/LXGMAX/telecomadmin) | zte | 中兴（文档） | DOCS-ONLY | Docs / MIT |
| [Hooliby__telecomadmin](https://github.com/Hooliby/telecomadmin) | other | 电信（小翼管家路线） | UNVERIFIED | Python / NO-LICENSE |
<!-- MATRIX:END -->

矩阵由 `python tools/ont.py matrix --write` 从 `data/index.json` 生成，改目录后跑一次即同步。

## 按家族的实际路线

### 中兴 ZXHN（telnet.gch / webFac）

1. `python tools/ont.py probe 192.168.1.1` 确认是否 `.gch` 框架
2. 走 `Hut-hzf__ung220z-tool`：`telnet.gch` 开 telnet → `CMCCAdmin` 登录 → `sidbg 1 DB decry /userconfig/cfg/db_user_cfg.xml`
3. 需要 telnet 永久固化 + 全分区备份，走 `qiudz__zte-f7015tv3-telnet-solidify`（F7015TV3 实测，含 TFTP 服务端脚本）
4. 电信统一门户在 80 端口（LuCI 外壳），原生管理口常在 8080。probe 判到 unknown 时先试 `-p 8080`

### 烽火 FiberHome

1. 主线：`/cgi-bin/telnetenable.cgi?telnetenable=1&key=<MAC>` → `admin` / `Fh@<MAC后6位大写>`
2. 深流程用 `Criogaid__CMModemPasswordRetrieval`：factory.conf → cfg_cmd → 工厂 CLI 三路径回退
3. V4 固件把 `telnetenable.cgi` patch 掉的，用 `gxxk-dev__telecomadmin_for_HG5143F-ONU`
4. HG6143D1 用 `PTCRY233__HG6143D1_KEY`（脚本在 releases 里）

### 华为 HG / HN

1. `HG8321R` 走「使能」：`QingNetwork__FuckingHuaweiHG8321R`，**英文键盘布局**，内含维修使能工具 V5
2. 新版 R25 平台（如 HN8141N）三个已知坑：`login.cgi` 需带 `Cookie: body:Language:chinese:SubmitType=Login:id=-1`；`GetRandCount.asp` 返回十六进制 token，别用 `re.sub(r"\D","")` 洗；登录判定看 `/CustomApp/index.asp` 与 `/frame.asp`，不是 `/CtcApp/preindex.asp`
3. 上游 issue 原文：Hut-hzf/ung220z-tool#64

### 九联 Unionman / 吉比特 HSAN

1. 首选 `Hut-hzf__ung220z-tool`（UNG220Z 唯一真机验证）
2. 吉比特 H1s-3 / H2-3 用 `anbola__h1s3-onu-tool`，内置便携 Python 运行时，换电脑零安装；v1.0.0 默认只读超密，`--export` 才导配置
3. 读 `/config/workb/backup_lastgood.xml` 明文配置的路线见 `CoiiChan__cmcc-ont-password-tool`

### 天邑 TEWA（电信天翼网关）

1. 先分芯片：博通 `TY968xxx` 用 `1138523867__china-telecom-ont-super-admin-password`；海思 `Hi5682` 算法不同
2. 只想解配置：`qinglvsuan__TEWA-Config-Decryptor`（`-i db_user_cfg.xml -o out.xml`）出来后自己 grep
3. `invinciberry__tewa-modem-extractor` 是自动化版本

### 诺基亚贝尔 / ALCL

`E-140W-P`：`js-shi__E-140W-P_TelecomAdmin_Rel` 直接给 exe；`xiaozhuai__telecomadmin-superman` 已归档但 Go 源码可读。
`G-140W-MD`：`Angelysss__G-140W-MD_Optical_modem_hacking` 是纯文档流程（拔光纤 → Reset → 默认超密 → telnet root）。

## 排障：按现象定位

| 现象 | 大概率原因 | 下一步 |
|---|---|---|
| HTTP 404，第一步就挂 | 打到门户服务，不是原生管理口 | 换 `-p 8080`；probe 看 title |
| HTTP 403 | `telnetenable.cgi` 被固件封了 | 换拆机或工厂模式路线，或对应 V4 分支仓 |
| 400 Bad Request | 口令里的 `%` / `&` 没编码 | 用 `%25` 版本，见 ung220z-tool README 的 `%` 坑 |
| telnet 连不上 | 23 端口未开或被 TR-069 关掉 | 先开 telnet；GM232 这类需恢复出厂后立刻开，再让 TR-069 下发 |
| 登录成功但没凭据 | 认证过了、实际启用动作被跳过 | 以真实连接结果为准，别只看脚本打印的成功字样 |
| 配置解开是密文 | 用错家族工具 | 中兴 `sidbg`、天邑另一套、烽火 `load_cli factory`，各有各的算法 |

## 上游同步

```bash
PROXY=http://127.0.0.1:7897 bash tools/sync-upstream.sh   # 国内网络走代理
python _meta/gen_manifest.py                              # 刷新 commit sha 清单
python tools/ont.py matrix --write                        # 刷新 README 矩阵
```

## 许可证与再分发

27 个上游的许可各不相同，NOTICE.md 有逐仓清单，要点：

- **MIT**：ung220z-tool、qiudz、gxxk-dev、Guyungy、1138523867、kenzok8、LXGMAX —— 保留版权声明即可
- **CC-BY-NC-SA**（禁止商用 + 相同方式共享）：Criogaid、AITIAN-GH、QingNetwork —— 商用场景要单独处理
- **无 LICENSE 文件**：其余 15 个仓，默认保留所有权利。这类代码放进公开仓库属于再分发，先联系作者或只保留链接

因此本仓库默认 **private**（个人使用）。要转 public，先把无许可与 NC 的目录移出去，或逐个拿到作者授权。

## 使用范围

每个上游 README 都写了自己的前提：自有设备，或已获管理权限的设备。合集沿用它。

## 致谢

27 个上游作者，完整清单见 NOTICE.md。这个仓库只做了目录、调度和排障笔记，提取逻辑全部来自他们。
