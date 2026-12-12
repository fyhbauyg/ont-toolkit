# 中兴天翼光猫 ZXHN F7015TV3 (`V4.3.0P1T1`) Telnet 永久固化教程与 `webFac v3` 一键工具

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Device](https://img.shields.io/badge/Device-ZTE%20ZXHN%20F7015TV3-0072CE)](#1-适用型号与背景)
[![Protocol](https://img.shields.io/badge/Protocol-webFac%20v3%20(re__rand)-orange)](docs/webfac-v3-protocol.md)

本项目提供针对 **中兴 10G XG-PON 天翼光猫 `ZXHN F7015TV3`（实测固件 `V4.3.0P1T1`）** 及同代采用 **`webFac v3 (re_rand)`** 工厂协议机型的**免拆机一键开启与永久固化 Telnet Root** 完整工具链及运维实战手册。

---

## 💡 痛点背景：为什么常规工具在 `V4.3.0P1T1` 上全部报错？

在 2024 年底起推送的中兴新固件（如 `V4.3.0P1T1`）中，官方对 `8080` 端口工厂接口进行了升级：
1. **协议升级为第 3 代 `re_rand` 变体**：社区广泛使用的 `zteOnu v0.1.3`、`fibercat-cli`、`zte_modem_tools` 等工具仅支持第 1 代（空响应）与第 2 代（`newrand=`），面对 `re_rand=<a>&<seed>&<MAC>` 会直接握手失败；
2. **引入二层真实网卡 MAC 模幂证明**：客户端必须根据服务端下发的设备 MAC 与**电脑真实网卡物理 MAC** 实时求解 22 个模幂编码字（`SendInfo.gch?info=22|`），光猫从 ARP 层核验通过后才允许认证；
3. **运营商 ITMS 随机覆盖超密**：插纤联网状态下，电信 ITMS 会将 `telecomadmin` 超级密码随机改走，且新固件 `sendcmd` 对所有密码字段均做 `******` 掩码隐藏。

**本仓库解决方案**：
- ✅ 纯 Python 完整实现 **`webFac v3 (re_rand)` 协议**，**跨平台自动探测本机出口网卡真实 MAC**（无需手工查改 MAC、无需修改本机网卡配置）；
- ✅ 提供 **「已知超密 30 秒直通固化」** 与 **「未知超密：拔光纤离线一键全自动重置 $\rightarrow$ 开临时 Telnet $\rightarrow$ 永久固化 $\rightarrow$ 重启验证」** 双模式脚本；
- ✅ 写入关键字段 **`Lan_EnableAfterOlt=1`**，**实测插回光纤触发电信 ITMS 重新注册与下发后，永久 Telnet 依然稳固存活**，后续随时可通过 Telnet 一行命令重设 `telecomadmin` 超密！
- ✅ 附赠支持 **16 位块号回绕（突破 32MB 截断限制）与重传去重** 的专用 TFTP 服务端，一键无损备份全部 13 个 MTD 闪存分区（含 `104MB` 大分区）。

---

## 1. 适用型号与背景

| 项目 | 实测规格 |
| :--- | :--- |
| **设备型号** | 中兴 `ZXHN F7015TV3`（10G XG-PON，2.5GE 口天翼网关） |
| **实测固件版本** | `V4.3.0P1T1`（同样适用于同代返回 `re_rand=` 的中兴新固件光猫） |
| **SoC / 内核** | 中兴 `ZX279133` 双核 Cortex-A53 (`aarch64`)，Linux `5.4.196` |
| **管理端口区分** | `80` 端口 = 简版 LuCI（功能残缺，端口映射无效）；**`8080` 端口 = 传统完整管理界面 + `webFac` 工厂服务** |

---

## 2. 目录结构

```text
zte-f7015tv3-telnet-solidify/
├── scripts/
│   ├── zte_webfac_v3.py         # webFac v3 (re_rand) 协议核心实现 + 已知超密一键固化工具
│   ├── auto_solidify_offline.py # 未知超密场景：拔光纤离线全自动 (重置->开Telnet->固化->验证) 脚本
│   ├── 一键离线固化.bat          # Windows 双击运行向导封装
│   ├── tftp_server.py           # 支持 >32MB 块号 65535 回绕与去重的光猫备份专用 TFTP 服务端
│   └── backup_mtd_all.py        # 全自动顺序备份 12 个 mtd 分区 + cspd 并校验尺寸
├── docs/
│   ├── webfac-v3-protocol.md    # webFac v3 (re_rand) 密钥池、AES-192-ECB 与模幂 MAC 证明完整逆向文档
│   └── sendcmd-reference.md     # sendcmd 高频表实战手册 (改超密 / 8080 真端口映射 FWPM / 自定义 DHCP DNS)
├── requirements.txt             # Python 依赖 (requests, pycryptodome)
└── LICENSE
```

---

## 3. 准备工作（必看）

1. **安装 Python 依赖**（推荐 Python 3.9+）：
   ```bash
   pip install -r requirements.txt
   ```
2. **网线直连光猫 LAN 口**：
   因为 `webFac v3` 会在光猫 ARP 表中校验电脑网卡的二层 MAC 地址，操作时**请将电脑用网线直接插在光猫 LAN 口**（获取 `192.168.1.x` 地址），不要隔着二级路由器的 NAT 运行固化脚本。（固化完成后日常访问 Telnet 则无此限制）。
3. **无需关闭 Clash / 代理软件，但请注意 TUN 模式**：
   脚本内部已设置 `session.trust_env = False` 自动绕过系统 HTTP 代理；若开启了 Clash/Mihomo 的 **TUN 虚拟网卡模式** 且拦截了 `192.168.1.0/24`，建议临时关闭 TUN 开关后再执行，确保二层源地址纯净。

---

## 4. 固化教程（按你的情况二选一）

### 路径 A：已知当前 `telecomadmin` 超级密码（免重置、不断网，1 分钟搞定）

如果你手头已有正确的超级管理员密码（例如刚装机找装维要到了超密，无需恢复出厂）：

```bash
python scripts/zte_webfac_v3.py auto \
    -H 192.168.1.1 \
    -u telecomadmin \
    -p "你的当前超级密码" \
    --telnet-user root \
    --telnet-pass "设置你的永久Telnet强密码"
```

> 如果只想临时开启 Telnet 看看而不写入重启，可将子命令 `auto` 换成 `creds`。

---

### 路径 B：超密未知 / 已被电信随机改走（拔光纤离线一键全自动固化）

这是最常见的场景。**无需事先备案宽带参数**——只要先拔下光纤做完离线固化，最后插回光纤，运营商 OLT/ITMS 会在 2~3 分钟内自动重新下发宽带与语音配置恢复上网，而固化的永久 Telnet 会因为设置了 `Lan_EnableAfterOlt=1` **完好保留**！

#### 离线全自动流程时序

```mermaid
flowchart LR
    A["1. 手动拔下光猫光纤<br/>电脑网线接光猫 LAN"] --> B["2. 脚本调 80 口 LuCI<br/>自动触发恢复出厂"]
    B --> C["3. 等待 8080 恢复<br/>默认超密 nE7jA%5m 生效"]
    C --> D["4. webFac v3 握手<br/>拿到临时 Telnet"]
    D --> E["5. 写入 TelnetCfg 固化<br/>Lan_EnableAfterOlt=1<br/>DB save & reboot"]
    E --> F["6. 自动登录验证成功!<br/>插回光纤自动下发恢复上网"]
```

#### 操作步骤

1. **拍照记录光猫背面贴纸信息**（普通默认管理密码、LOID 逻辑 ID 以备万一），然后**拔下光猫尾纤**（注意捏住蓝色/绿色塑料卡扣垂直拔出，切勿触碰纤芯端面或大幅弯折光纤）。
2. **运行全自动离线脚本**：
   - Windows 用户可直接双击运行 [`scripts/一键离线固化.bat`](scripts/一键离线固化.bat)；
   - 或在终端执行（推荐自定义一个强 Telnet 密码）：
     ```bash
     python scripts/auto_solidify_offline.py --telnet-pass "设置你的永久Telnet强密码"
     ```
   - 根据提示输入**光猫背面贴纸上的默认普通密码**（若你已经手动用卡针长按 Reset 孔 10 秒恢复了出厂，直接按回车跳过阶段 1 即可）。
3. **静候约 5~6 分钟**：脚本会自动等待两次重启并完成永久登录校验，屏幕打印 `🎉 固化成功!` 并生成本地日志 `固化结果.txt`。
4. **插回光纤**：等待光猫 PON 灯常亮、ITMS 自动下发配置，宽带与固话即刻恢复正常！

---

## 5. 全闪存分区无损备份（强烈推荐在固化后执行一次）

F7015TV3 共有 13 个核心分区（其中 `mtd9/10` 双内核各 `48MB`，`mtd11_plugin_data` 达 `104MB`，`mtd3_parameter_tags` 存放设备 SN/MAC 与独有配置加密密钥）。普通简易 TFTP 工具在传输超过 `32MB`（65535 × 512B）的分区时会因 16 位块号溢出而卡死或损坏镜像。

请使用本仓库内置的专用备份套件：

1. **终端 1：启动支持块号回绕与重传去重的 TFTP 接收服务端**（Windows 弹出防火墙提示请勾选允许）：
   ```bash
   python scripts/tftp_server.py --out-dir ./onu_backup
   ```
2. **终端 2：启动自动顺序备份脚本**（自动探测本机局域网 IP 并逐一核对分区字节数）：
   ```bash
   python scripts/backup_mtd_all.py -p "你的永久Telnet密码" --out-dir ./onu_backup
   ```
3. 完成后检查 `./onu_backup/SHA256SUMS.txt` 并妥善冷备保存。

---

## 6. 固化后的黄金运维技巧（摘自 [`docs/sendcmd-reference.md`](docs/sendcmd-reference.md)）

### ① 超密又被电信改走了？一行命令随时改回！
插回光纤或重启后 ITMS 把 `telecomadmin` 密码改成了随机值完全不用慌，登录永久 Telnet 执行：
```sh
sendcmd 1 DB set DevAuthInfo 0 Pass "YourNewSuperPass"
sendcmd 1 DB save
```
**无需重启光猫**，现在直接打开 `http://192.168.1.1:8080/login.cgi` 即可用新超密登录！

### ② 为什么光猫里配的“端口映射”外网不通？（80 假界面 vs 8080 真界面）
- **千万不要用 `http://192.168.1.1`（80 口简版 LuCI）里的“网络映射”**！该页面是无效摆设，不会写入底层配置库。
- **正确姿势**：访问 **`http://192.168.1.1:8080/login.cgi`** $\rightarrow$ **「应用 $\rightarrow$ 高级NAT设置 $\rightarrow$ 虚拟服务器设置」**（选择上网连接如 `2_INTERNET_R_VID_41`）。保存后写入 `FWPM` 表并自动渲染至 `iptables -t nat` 的 `portmapp` 链，重启与重拨换 IP 均持久有效！

### ③ 光猫改自定义 DHCP DNS 不生效？必须改 `DnsServerSource=1`！
想让光猫 DHCP 给局域网设备下发旁路由或二级路由的去广告 DNS（如 `192.168.1.2`），仅填 DNS 地址会被忽略，必须先将 `DnsServerSource` 置为 `1`：
```sh
sendcmd 1 DB set DHCPSHostCfg 0 DnsServerSource 1
sendcmd 1 DB set DHCPSHostCfg 0 DNSServers1 192.168.1.2
sendcmd 1 DB set DHCPSHostCfg 0 DNSServers2 223.5.5.5
sendcmd 1 DB save
sendcmd -pc kill $(ps | grep "[d]nsmasq" | awk '{print $1}')
```

### ④ 8080 网页登录提示密码错误或一直失败？
`8080` 登录带有防爆破锁定机制：连续 3 次密码或令牌错误会触发 **60 秒静默锁定**，锁定期内继续点击登录会不断重置 60 秒倒计时——若输错请停手静等满 1 分钟再试。

---

## ⚠️ 免责与安全声明

1. 本仓库代码与逆向协议文档仅面向宽带用户对自有家庭网关进行互操作性研究、灾备保护与局域网优化学习，严禁用于任何未授权网络设备或商业牟利。
2. **严守公网安全红线**：`TelnetCfg` 中的 **`Wan_Enable` 必须始终保持为 `0`**，切勿将光猫的 Telnet (`23`) 或管理后台 (`80`/`8080`) 映射暴露到公网，并且建议将默认固化密码修改为你自己的高强度随机密码。
3. 恢复出厂设置前请确认已知家庭宽带拨号状态（标准省份插回光纤会由局端 ITMS 自动下发配置；极少数不走自动下发的地区请先备份好 PPPoE 宽带账号密码与 VLAN ID）。操作风险自负。

## 致谢与参考

- `webFac v3 (re_rand)` 密钥池与模幂逆映射算法参考了社区对 `go_build_zte_go` (`starofys/zte-telnet`) 的协议分析研究，并结合 `ZXHN F7015TV3 V4.3.0P1T1` 实机抓包与 `cspd` 分析验证完善。

## License

[MIT License](LICENSE)
