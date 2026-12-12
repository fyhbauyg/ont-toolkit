# ZTE 光猫工具集

针对 ZTE 光猫（ONU/ONT）的实用工具脚本。

## 脚本说明

### 1. `enable_permanent_telnet.py` — 一键开永久 Telnet

通过 ZTE 工厂模式握手协议，自动获取临时 Telnet 凭证，登录光猫配置 `root/Zte521` 账户并提权普通账户。

**用法：**

```bash
python enable_permanent_telnet.py --host 192.168.1.1:80 --username CMCCAdmin --password aDm8H%MdA --mac 00:00:00:00:00:00
```

| 参数 | 说明 |
|------|------|
| `--host` | 光猫地址（IP:端口） |
| `--username` | Web 管理员用户名（移动默认: CMCCAdmin） |
| `--password` | Web 管理员密码（移动默认: aDm8H%MdA） |
| `--mac` | 自己电脑的 MAC 地址 |
| `-v` | 详细调试输出 |

**依赖：** `pycryptodome` `telnetlib3`

---

### 2. `zte_patrina_decrypt.py` — 配置文件解密

解密 ZTE 光猫导出的配置文件（`cfg` 文件），支持标准加密、嵌套加密、Youhua 偏移等多种格式。

**用法：**

```bash
python zte_patrina_decrypt.py db_user_cfg.xml paramtag
```

输出文件默认为 `de_<原文件名>`。

**依赖：** `pycryptodome`

## 注意事项

- 所有脚本均收集于网络, 本仓库只做整理
- 仅用于学习和合法的设备维护用途
- 操作前请备份光猫原始配置
- 不同运营商默认账号密码可能不同，请根据实际情况调整参数
