# 中兴光猫 webFac v3 (`re_rand` 变体) 工厂协议完整规范

适用固件：**中兴 ZXHN F7015TV3 `V4.3.0P1T1`** 及 2024 年 10 月后发布的同代新固件族。

> 💡 **为什么主流开源工具失效？**
> 社区常见的 `zteOnu v0.1.3`、`zte_modem_tools`、`fibercat-cli` 等工具仅支持第 1 代（`SendSq` 空响应）与第 2 代（`newrand=` 响应，`SendInfo` 为空载荷 `info=6|`）。
> 在第 3 代 `re_rand` 固件中，中兴更换了第 3 套密钥池，并引入了**基于模幂逆映射的设备 MAC + 客户端网卡真实物理 MAC 双向证明机制**。

---

## 1. 协议交互全流程

全部通信基于 **HTTP `8080` 端口**（请求头 `Content-Type: text/plain`，注意务必关闭本机 HTTP 系统代理防止劫持 `192.168.1.1`）：

```mermaid
sequenceDiagram
    participant PC as 客户端 (电脑)
    participant ONU as 光猫 (192.168.1.1:8080)

    PC->>ONU: 1. POST /webFac ("SendSq.gch")
    ONU-->>PC: HTTP 400 (复位状态机，正常)
    PC->>ONU: 2. POST /webFac ("RequestFactoryMode.gch")
    ONU-->>PC: 服务端主动断开连接 (正常)
    PC->>ONU: 3. POST /webFac ("SendSq.gch?rand=0\r\n")
    ONU-->>PC: HTTP 200 ("re_rand=<a>&<seed>&<6字节设备MAC>")
    Note over PC: 派生 AES-192-ECB 密钥<br/>构造 22 字模幂 SendInfo 载荷
    PC->>ONU: 4. POST /webFacEntry (AES 加密 SendInfo.gch?info=22|<88B>)
    ONU-->>PC: HTTP 200 (ARP 层真实 MAC 校验通过)
    PC->>ONU: 5. POST /webFacEntry (AES 加密 CheckLoginAuth.gch?version50&user=...&pass=...)
    ONU-->>PC: HTTP 200, 解密响应为 "FactoryMode.gch" (401=密码错并销毁会话)
    PC->>ONU: 6. POST /webFacEntry (AES 加密 FactoryMode.gch?mode=2&user=notused)
    ONU-->>PC: HTTP 200, 解密得 "FactoryModeAuth.gch?user=<临时账号>&pass=<临时密码>"
```

---

## 2. 会话密钥推导（第 3 密钥池 + `AES-192-ECB`）

客户端固定发送 `rand=0`，索引仅由服务端返回的 `re_rand`（`0..59`）决定：

```python
KEY_POOL = bytes([
    0x9C, 0x33, 0x75, 0xD1, 0x1C, 0x42, 0x45, 0x37, 0x18, 0x48,
    0x91, 0x73, 0x17, 0x45, 0x79, 0x44, 0x43, 0xD7, 0xD5, 0x73,
    0x33, 0x54, 0x76, 0xD2, 0xC5, 0xF1, 0x2C, 0x4F, 0x7A, 0xBA,
    0x61, 0xD9, 0x5C, 0x69, 0xDF, 0x8C, 0xD2, 0x1C, 0xDE, 0x3B,
    0x35, 0x2D, 0x2F, 0xE1, 0xDE, 0x4C, 0x77, 0xF5, 0x1A, 0x65,
    0xD1, 0xFE, 0x18, 0x43, 0x8E, 0xA7, 0x42, 0x08, 0x04, 0x78,
    0xD5, 0xE4, 0xF3, 0x34, 0xA4, 0xD3, 0xF2, 0x36, 0x47, 0x6D,
    0x86, 0x9D, 0x42, 0x65, 0x13, 0x42, 0xDC, 0x42, 0x99, 0x48,
    0xDC, 0x67, 0x9F, 0x9E, 0xDC, 0x46, 0x37, 0x5F, 0x84, 0x9F,
    0x6F, 0x76, 0xCE, 0x79, 0x4F, 0x49,
])

idx = re_rand % 60
session_key = bytes(b ^ 0xA5 for b in KEY_POOL[idx : idx + 24])  # 24 字节 = 192 bit
```

- **加密填充**：`AES-192-ECB` 零填充（注意：即使明文长度恰好是 16 的整数倍，仍需补满一整块 16 个 `0x00`，即 `b"\x00" * (16 - len(data) % 16)`）。
- **解密容错**：服务端 C 代码在返回密文时偶因 `strlen` 遇到 `\x00` 截断导致响应体非 16 字节倍数，客户端解密前若发现 `len(resp) % 16 != 0` 应先补 `\x00` 对齐后再解密。

---

## 3. `SendInfo` 模幂 MAC 证明载荷（22 × LE-uint32 = 88 字节）

服务端内置轻量级字节码校验器，要求客户端提交 22 个小端序 `uint32` 整数（每个整数的 4 个字节均取自字符集 `lmaoztebcdfghijknpqrsuvwxy`）：

1. **前 4 个 Header 字**：分别满足 `pow(num, 0x1687, 0x7561)` 等于 `[0, 1, 0, 0x1687]`；
2. **后 18 个 MAC 字**：分别满足 `pow(num, 1, 0x1687) & 0xFF` 等于 `设备MAC(6B) + 客户端网卡MAC(6B) + 客户端网卡MAC(6B)` 的对应字节；
3. **拼接格式**：`"SendInfo.gch?info=22|" + 88字节二进制`，经 `AES-192-ECB` 加密后 POST 至 `/webFacEntry`。

> ⚠️ **二层直连要求**：光猫会从自身 ARP 表核验发起 TCP 连接的客户端真实二层 MAC 是否与载荷后 12 字节匹配。因此**电脑必须直连在光猫同一二层局域网内**（有线直连光猫 LAN 口，不能隔着二级路由器的 NAT 访问光猫来跑 `webFac`）。无需修改电脑网卡自身 MAC，本仓库 [`zte_webfac_v3.py`](../scripts/zte_webfac_v3.py) 会自动探测本机出口网卡真实 MAC 填入载荷。

---

## 4. 三代 `webFac` 协议对照表

| 协议版本 | `SendSq.gch?rand=N` 响应特征 | 密钥池与派生方式 | `SendInfo` 载荷 |
| :--- | :--- | :--- | :--- |
| **v1** | 空响应 | 密钥池 1，直接按客户端所发 `rand` 索引 | 无此步骤 |
| **v2** | `newrand=<M>` | 密钥池 2，`((0x1000193 * rand) & 0x3F ^ M) % 60` | 仅固定空头 `SendInfo.gch?info=6\|` |
| **v3 (本项目)** | `re_rand=<A>&<seed>&<6B_MAC>` | 密钥池 3，`KEY_POOL[A % 60 : +24] ^ 0xA5` | `SendInfo.gch?info=22\|` + 88B 模幂 MAC 证明 |
