# 冬阳光猫工具箱 · 多机型超密读取与配置备份

家庭光猫的超密、宽带账号读取与配置备份工具。双击 `一键读超密_v1.0.0.bat` 即用，换电脑零安装；其他机型走配套脚本。

> **合规前提**：仅限本人或已明确授权的设备。未经授权访问他人网络设备违反《网络安全法》及《刑法》第 285 条。

## 支持机型（先看这一张表）

| 机型 | 支持方式 | 验证状态 |
|---|---|---|
| 吉比特 **H1s-3 / H2-3**（移动定制，新固件确认码） | `一键读超密_v1.0.0.bat` | ✅ **实机验证** |
| **UNG220Z**（九联 / 友华 Unionman） | `ung220z.py` | ✅ 工具级验证 |
| 中兴 **ZXHN G7615** | `ontkit_cli.py zte` / `models/g7615.py` | 🧪 webFac 协议已移植，未真机复现 |
| 华为 **HS8145X6 / B866-L1** | `ontkit_cli.py huawei` / `models/*.py` | 🧪 实验性 |
| 烽火 **HG6042A1** | `ontkit_cli.py fiberhome` / `models/hg6042a1.py` | 📄 公开案例，未复现 |
| 九联 UNG853H、吉比特 H3-2 | `models/ung853h.py`、`models/h3_2.py` | 🧪 推断，待真机验证 |
| 华为 HG/HN、中兴 F 系列、贝尔/天邑/创维等集采机型 | 通用方法与机型库 | 📄 方法参考，需手工排查 |

- **方法不通用，先看贴纸型号**：H1s-3 走 `boaform`+确认码读明文 XML；UNG220Z 走 `.gch`+`sidbg` 解密；中兴走 `webFac` 工厂模式 + AES；华为走 `ssmp`；烽火走 `telnetenable.cgi`。
- 多厂商引擎 `ontkit/` 集成自 MIT 项目 **`Hut-hzf/ung220z-tool`**（许可见 `third_party/ONTKIT_LICENSE.txt`），已把第三方 AES 依赖替换为内置纯 Python 实现（通过 FIPS-197 标准向量验证），保持零安装。
- 上游记录的 UNG953h1-S、GM232、UNP720Z、SK-D740L 等仅为社区案例或未验证反馈，**不计入已支持**。

## 核心特点

- **零安装**：内置 Python 3.13.7 便携运行时（`runtime/`），无需装 Python、无需管理员权限、不改系统设置；整个文件夹拷到新电脑即可用。
- **默认只读**：双击只读取超密与宽带账号，**不自动生成配置备份**。
- **按需备份**：看完结果后输入 `B` 回车才导出完整配置 `tar.gz`；按毫秒时间戳命名，历史备份不覆盖。
- **防误触退出**：只有输入 `Q` 回车才关窗；误触按键只重新显示提示，不会丢失屏幕结果。
- **中文兼容**：BAT 为 GBK + CRLF 编码，中文路径不乱码；解释器自检可跳过 Windows 商店的 `python.exe` 占位符。

## 快速开始

**H1s-3 / H2-3（一键工具）**

1. 电脑连接光猫的 WiFi 或 LAN 口，确认 IP 为 `192.168.1.x`。
2. 双击 `一键读超密_v1.0.0.bat`。
3. 查看屏幕输出的超级管理员账号/密码与宽带拨号账号/密码。
4. 窗口底部：`B` + 回车 = 备份完整配置；`Q` + 回车 = 关闭窗口。

命令行可选：`runtime\python.exe 一键读超密_v1.0.0.py --export`（读取并直接导出）；`runtime\python.exe 导出光猫配置.py`（仅导出）。

**UNG220Z**

运行 `runtime\python.exe ung220z.py`，按提示输入光猫地址与背面贴纸上的普通账号、密码；工具通过 `telnet.gch` 开启维护接口并解密配置库，输出当前有效的管理账号、Telnet 口令、宽带账号、WiFi 密钥。参数 `-i`（地址）、`-u`（账号）、`-p`（密码）、`--no-browser`（纯 HTTP）可用 `--help` 查看。

**中兴 / 华为 / 烽火（多厂商引擎）**

```bat
runtime\python.exe ontkit_cli.py probe -H 192.168.1.1
runtime\python.exe ontkit_cli.py zte -H 192.168.1.1 -p 8080 --mode factory --enable-telnet
runtime\python.exe ontkit_cli.py fiberhome -H 192.168.1.1 -m AA:BB:CC:DD:EE:FF
runtime\python.exe ontkit_cli.py huawei -H 192.168.1.1
```

先运行 `probe` 识别固件家族，再选对应引擎。首次使用建议 `--mode web` 只读探测，确认流程后再开 Telnet。按型号直达可运行 `models\g7615.py` 等入口。**这几类机型未在本人真机上验证，请按实际结果反馈。**

## 注意事项

- 产物 `工具日志_*.txt`、`ung220z_*.log` 与 `H1s3光猫配置_*.tar.gz` 含**明文密码**，用完即删，禁止外传或截图发群。
- 动态密码会变，需要时重新运行工具即可。
- H1s-3 的 Telnet 未开时，工具会用确认码自动开启并等待光猫重启；若 23 端口仍不通，拔光猫电源 10 秒再试。UNG220Z 若 `telnet.gch` 返回 404，说明不是 `.gch` 体系，换脚本无效。
- 不要删除 `runtime/` 文件夹，否则零安装能力失效。
- 仅用于设备维护与配置备份，请勿用于其他用途。

## 目录结构

| 文件 | 用途 |
|---|---|
| `一键读超密_v1.0.0.bat` | Windows 双击入口（GBK + CRLF） |
| `一键读超密_v1.0.0.py` | H1s-3 主脚本，`--export` 可显式导出 |
| `ung220z.py` | UNG220Z 配置读取脚本（MIT，源自 `Hut-hzf/ung220z-tool`） |
| `ontkit_cli.py` | 多厂商引擎统一入口（probe / zte / fiberhome / huawei） |
| `ontkit/` | 多厂商核心模块，含内置纯 Python AES（零第三方依赖） |
| `models/` | 按型号直达入口（g7615 / ung853h / h3_2 / hs8145x6 / b866l1 / hg6042a1） |
| `third_party/ONTKIT_LICENSE.txt` | 上游 MIT 许可原文 |
| `导出光猫配置.py` | H1s-3 独立备份脚本 |
| `runtime/` | 内置 Python 3.13.7 便携运行时 |
| `使用说明.txt` | 详细使用说明 |
| `VERSIONS.md` | 版本台账 |

## 版本

- **v1.0.0**（2026-11-26）：首个公开发布版本。整合此前全部迭代，集成 MIT 多厂商引擎 ontkit（中兴 / 华为 / 烽火），第三方 AES 依赖替换为内置纯 Python 实现，保持零安装。配套 Skill 版本同为 1.0.0。
- 后续更新按 `v1.0.1`、`v1.0.2`… 递增。历史内部迭代（v3.3 / v3.4 / v3.5）详见 `VERSIONS.md`。

## 许可与免责

一键工具及配套工具箱作者：冬阳，仅限个人合法设备维护使用。
`ung220z.py`、`ontkit/`、`models/` 为 MIT 许可（Copyright c 2026 Hut-hzf），许可原文见 `third_party/ONTKIT_LICENSE.txt`；本项目仅做集成与适配，未修改其核心协议实现（仅将 AES 依赖替换为内置实现以达成零安装）。
作者不对误用、数据泄露或设备损坏承担责任。
