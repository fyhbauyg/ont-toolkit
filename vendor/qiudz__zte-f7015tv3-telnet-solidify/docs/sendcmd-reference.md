# 中兴光猫 `sendcmd` 配置库实战手册（实测于 V4.3.0P1T1）

获取永久 Telnet Root 后，光猫几乎所有持久化业务配置均由核心守护进程 `cspd` 管理，通过 `sendcmd 1 DB` 命令读写并在闪存落盘。

---

## 1. 通用命令语法

```sh
# 1. 查看指定表全部字段（注：新固件中密码类字段均显示为 ****** 掩码，不可读明文，但可直接 set 覆盖！）
sendcmd 1 DB p <表名>

# 2. 查看表结构元数据（行数、主键等）
sendcmd 1 DB pti <表名>

# 3. 修改指定行、指定字段的值
sendcmd 1 DB set <表名> <行号> <字段名> <新值>

# 4. 新增一行 / 删除一行
sendcmd 1 DB addr <表名>
sendcmd 1 DB delr <表名> <行号>

# 5. 【必做】将修改持久化保存到 NAND 闪存（否则重启丢失！）
sendcmd 1 DB save

# 6. 通知 pc 守护进程优雅重启某个子服务（如 dnsmasq）
sendcmd -pc kill <进程PID>
```

---

## 2. 核心高频数据表详解

### 2.1 `TelnetCfg`（永久固化核心表）

| 字段名 | 推荐固化值 | 作用说明 |
| :--- | :--- | :--- |
| `Lan_Enable` | `1` | 开启局域网 LAN 侧 Telnet 服务 |
| `Wan_Enable` | **`0`** | **【安全红线】严禁在公网 WAN 侧暴露 23 端口，永远保持 `0`** |
| `Lan_EnableAfterOlt` | **`1`** | **【防掉关键】光猫注册 OLT / 接受 ITMS 下发后依然保持 LAN Telnet 开启** |
| `TSLan_UName` / `TSLan_UPwd` | `root` / `<强密码>` | 局域网登录用户名与密码 |
| `TS_UName` / `TS_UPwd` | `root` / `<强密码>` | 同步设置账号密码 |
| `InitSecLvl` | `3` | 登录后直接赋予最高管理员权限级别 |
| `Max_Con_Num` | `99` | 最大并发连接数 |
| `ExitTime` / `CloseServerTime` | `999999` / `9999999` | 禁用空闲会话自动踢出与服务自动关闭 |

> 注：部分老款机型教程提到的 `InitSecLvl3ExitTime` 字段在 `V4.3.0P1T1` 中不存在，无需设置。

---

### 2.2 `DevAuthInfo`（8080 传统后台与超级管理员密码表）

当插拔光纤或运营商 ITMS 重新下发把 `telecomadmin` 超密随机改走时，无需再次重置光猫，直接在已固化的 Telnet 中执行一行即可瞬间改回你自己的超密（对 `8080` 界面与 `webFac` **立即生效，无需重启**）：

```sh
# 将行 0 (telecomadmin) 的密码重置为你指定的密码
sendcmd 1 DB set DevAuthInfo 0 Pass "YourStrongAdminPass"
sendcmd 1 DB save
```

还可以将行 1 普通账号 `useradmin` 的权限等级从 `2` 提权至 `1`（管理级），使其登录 `http://192.168.1.1:8080/login.cgi` 时也能看到包含「高级 NAT 设置」在内的完整菜单：

```sh
sendcmd 1 DB set DevAuthInfo 1 Level 1
sendcmd 1 DB save
```

---

### 2.3 `FWPM`（外网端口转发 / 虚拟服务器 —— 认准 8080 真界面！）

> ⚠️ **重大避坑：区分真假两个 Web 界面！**
> - ❌ **假通道（`http://192.168.1.1` 80 端口 LuCI 简版界面）**：其中的“网络映射”页面在 `V4.3.0P1T1` 上属于半残摆设，添加规则后既不写入 `FWPM` 表，也不会在 `iptables` 生成转发规则！
> - ✅ **真通道（`http://192.168.1.1:8080/login.cgi` 传统完整界面）**：进入 **「应用 $\rightarrow$ 高级NAT设置 $\rightarrow$ 虚拟服务器设置」**（WAN 连接选择上网通道如 `2_INTERNET_R_VID_41`）。保存后直接写入 `FWPM` 表，`cspd` 会自动在 `iptables -t nat` 的 `portmapp` 链渲染 DNAT 规则，**光猫重启不丢、PPPoE 重拨换公网 IP 自动刷新**！

命令行核验端口转发是否真正生效：
```sh
sendcmd 1 DB p FWPM
iptables -t nat -L portmapp -n -v
```

---

### 2.4 `DHCPSHostCfg`（局域网 DHCP 与自定义内网 DNS 避坑）

如果你在光猫拨号模式下希望让光猫 DHCP 给全屋设备下发内网自建 DNS（如旁路由 / 二级路由 SmartDNS / AdGuard Home，假设地址为 `192.168.1.2`），**必须同时将 `DnsServerSource` 改为 `1`**！

- 出厂默认 `DnsServerSource=0` 时，光猫会无视你填写的 `DNSServers1`，强行给所有终端下发 `192.168.1.1`！

```sh
sendcmd 1 DB set DHCPSHostCfg 0 DnsServerSource 1
sendcmd 1 DB set DHCPSHostCfg 0 DNSServers1 192.168.1.2
sendcmd 1 DB set DHCPSHostCfg 0 DNSServers2 223.5.5.5
sendcmd 1 DB save

# 重启 dnsmasq 立即生效（客户端重新获取 DHCP 租约即可拿到新 DNS）
sendcmd -pc kill $(ps | grep "[d]nsmasq" | awk '{print $1}')
```

---

### 2.5 `WANC`（WAN 连接、改桥接与 TR069 说明）

执行 `sendcmd 1 DB p WANC` 可查看全部 WAN 连接实例：
- 通常行 0 为 `1_TR069_VOICE_R_VID_46`（承载电信远程管理 `TR069` 与固话语音 `VOIP`）；
- 上网连接通常为 `2_INTERNET_R_VID_41`（如 `ViewName=IGD.WD1.WCD2.WCPPP1`）。
- 由于 `TelnetCfg` 设置 `Lan_EnableAfterOlt=1` 后**实测可完美扛过 ITMS 重新注册与配置下发**，一般**不建议删除或破坏 `TR069`**（以免影响固话语音或局端工单下发）；如需改路由器 PPPoE 桥接，仅在 `8080` 完整后台修改 `INTERNET` 上网连接为桥接模式即可，切勿改动 `TR069_VOICE` 连接。

---

## 3. 如何离线提取固件全部隐藏表名？

新固件中的 `/userconfig/cfg/db_user_cfg.xml` 由 `mtd3` 参数区中的设备独有密钥（Indiv Key）加密存储，无法直接文本查看。若想探索全部 200+ 张隐藏数据表定义，可从备份出来的 `/kmodule/bin/cspd` 二进制中用一行 Python 提取：

```python
import re
data = open("onu_backup/cspd.bin", "rb").read()
tables = sorted(set(m.decode() for m in re.findall(rb"dbDef([A-Z][A-Za-z0-9_]+)", data)))
print(f"共发现 {len(tables)} 张表:", tables)
```
