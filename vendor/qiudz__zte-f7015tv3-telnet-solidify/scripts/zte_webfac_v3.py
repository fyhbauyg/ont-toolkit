#!/usr/bin/env python3
"""中兴天翼光猫 ZXHN F7015TV3 (V4.3.0P1T1 等 2024+ 新固件) webFac v3 (re_rand) 协议完整实现与一键 Telnet 固化工具。

背景：
2024 年底起中兴新固件将 8080 端口工厂协议升级为第 3 代 `re_rand` 变体（现有 zteOnu v0.1.3、fibercat-cli 等仅支持 v1/v2）：
  1. SendSq.gch?rand=0  -> 返回 `re_rand=<a>&<seed>&<设备MAC 6字节>`
  2. 会话密钥           -> `KEY_POOL[a%60 : a%60+24] ^ 0xA5` (AES-192-ECB, 零填充)
  3. SendInfo 载荷      -> 22 个 LE-uint32 字: `[H(0),H(1),H(0),H(0x1687)] + MAC编码(设备MAC + 本机真实网卡MAC*2)`
  4. CheckLoginAuth.gch -> 验证超级管理员凭据，解密响应须为 `FactoryMode.gch`
  5. FactoryMode.gch    -> 获取限时有效的临时 Telnet 账号密码
  6. TelnetCfg 固化     -> 写入 `Lan_Enable=1` 与 `Lan_EnableAfterOlt=1` (防 ITMS 注册关闭) 并落盘 `DB save`

用法示例：
  # 1. 已知超密，直接全自动获取临时账号 -> 写入永久固化 -> 重启验证
  python scripts/zte_webfac_v3.py auto -u telecomadmin -p "nE7jA%5m" --telnet-pass "设置你的Telnet密码"

  # 2. 仅获取临时 Telnet 账号（不自动重启光猫）
  python scripts/zte_webfac_v3.py creds -u telecomadmin -p "nE7jA%5m"
"""
import argparse
import os
import platform
import re
import socket
import struct
import subprocess
import sys
import time
from typing import Optional, Tuple

import requests
from Crypto.Cipher import AES

# webFac v3 (re_rand) 固件内置第 3 密钥池（同协议族通用模型常量，非个人密钥）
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

ALPHABET = b"lmaoztebcdfghijknpqrsuvwxy"
MOD_EXP_H = (0x1687, 0x7561)  # Header 校验: pow(num, 0x1687, 0x7561)
MOD_MAC = 0x1687              # MAC 字节校验: pow(num, 1, 0x1687) & 0xff


def detect_outbound_ip(target_ip: str = "192.168.1.1") -> str:
    """探测本机前往光猫网段实际使用的路由出口 IPv4 地址。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target_ip, 8080))
        return s.getsockname()[0]
    finally:
        s.close()


def parse_mac_str(mac_str: str) -> bytes:
    cleaned = re.sub(r"[^0-9A-Fa-f]", "", mac_str)
    if len(cleaned) != 12:
        raise ValueError(f"无效的 MAC 地址格式: {mac_str!r} (示例: AA:BB:CC:DD:EE:FF)")
    return bytes.fromhex(cleaned)


def detect_outbound_mac(target_ip: str = "192.168.1.1") -> bytes:
    """跨平台自动探测本机通往光猫出口网卡的真实物理 MAC 地址（排除 TUN/虚拟网卡干扰）。"""
    local_ip = detect_outbound_ip(target_ip)
    sys_name = platform.system().lower()

    if sys_name == "windows":
        # 优先使用 PowerShell 精确按出口 IPv4 查询对应网卡 LinkLayerAddress
        ps_cmd = (
            f"$ip = Get-NetIPAddress -IPAddress '{local_ip}' -ErrorAction SilentlyContinue | Select-Object -First 1; "
            "if ($ip) { (Get-NetAdapter -InterfaceIndex $ip.InterfaceIndex).MacAddress }"
        )
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                stderr=subprocess.DEVNULL,
                timeout=6,
            ).decode("utf-8", errors="ignore").strip()
            if out:
                return parse_mac_str(out)
        except Exception:
            pass

        # 回退解析 ipconfig /all
        try:
            out = subprocess.check_output(["ipconfig", "/all"], timeout=6).decode("gbk", errors="ignore")
            blocks = re.split(r"\r?\n(?=\S)", out)
            for blk in blocks:
                if local_ip in blk:
                    m = re.search(r"([0-9A-Fa-f]{2}(?:-[0-9A-Fa-f]{2}){5})", blk)
                    if m:
                        return parse_mac_str(m.group(1))
        except Exception:
            pass

    elif sys_name == "linux":
        try:
            out = subprocess.check_output(["ip", "-o", "-4", "addr", "show"], timeout=5).decode("utf-8", errors="ignore")
            for line in out.splitlines():
                if f" {local_ip}/" in line:
                    iface = line.split()[1]
                    mac_txt = open(f"/sys/class/net/{iface}/address", encoding="utf-8").read().strip()
                    return parse_mac_str(mac_txt)
        except Exception:
            pass

    elif sys_name == "darwin":
        try:
            out = subprocess.check_output(["ifconfig"], timeout=5).decode("utf-8", errors="ignore")
            cur_mac = None
            for line in out.splitlines():
                if not line.startswith(("\t", " ")):
                    cur_mac = None
                m_eth = re.search(r"\bether\s+([0-9a-fA-F:]{17})\b", line)
                if m_eth:
                    cur_mac = m_eth.group(1)
                if f"inet {local_ip} " in line and cur_mac:
                    return parse_mac_str(cur_mac)
        except Exception:
            pass

    raise RuntimeError(
        f"无法自动识别出口 IP ({local_ip}) 对应的网卡 MAC 地址，请使用 --mac AA:BB:CC:DD:EE:FF 手动指定。"
    )


def _mod_pow(base: int, exp: int, mod: int) -> int:
    return pow(base % mod, exp, mod)


def build_maps(needed_mac_bytes: set) -> Tuple[dict, dict]:
    """在字母表 4 字节组合空间中逆向求解满足设备端 VM 模幂校验的 32 位整数。"""
    hdr_want = {0: None, 1: None, 0x1687: None}
    mac_want = {b: None for b in needed_mac_bytes}
    todo = len(hdr_want) + len(mac_want)
    for b1 in ALPHABET:
        n1 = b1
        for b2 in ALPHABET:
            n2 = n1 | (b2 << 8)
            for b3 in ALPHABET:
                n3 = n2 | (b3 << 16)
                for b4 in ALPHABET:
                    num = n3 | (b4 << 24)
                    r = _mod_pow(num, *MOD_EXP_H)
                    if r in hdr_want and hdr_want[r] is None:
                        hdr_want[r] = num
                        todo -= 1
                    mb = _mod_pow(num, 1, MOD_MAC) & 0xFF
                    if mb in mac_want and mac_want[mb] is None:
                        mac_want[mb] = num
                        todo -= 1
                    if todo == 0:
                        return hdr_want, mac_want
    raise RuntimeError("模幂逆映射求解不完整")


def _xor_a5(b: bytes) -> bytes:
    return bytes(c ^ 0xA5 for c in b)


def _zero_pad(b: bytes) -> bytes:
    return b + b"\x00" * (16 - len(b) % 16)


def aes_encrypt(key: bytes, data: bytes) -> bytes:
    return AES.new(key, AES.MODE_ECB).encrypt(_zero_pad(data))


def aes_decrypt(key: bytes, data: bytes) -> bytes:
    if len(data) % 16:
        data = _zero_pad(data)
    return AES.new(key, AES.MODE_ECB).decrypt(data).rstrip(b"\x00")


def new_http_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False  # 必须绕过本机 HTTP/Clash 系统代理
    return s


def post_raw(s: requests.Session, base_url: str, path: str, data: bytes, timeout: float = 6.0):
    try:
        resp = s.post(
            base_url + path,
            data=data,
            timeout=timeout,
            headers={"Content-Type": "text/plain"},
        )
        return resp.status_code, resp.content
    except requests.exceptions.RequestException as e:
        return None, type(e).__name__


def handshake(s: requests.Session, base_url: str) -> Optional[Tuple[int, bytes]]:
    """执行 webFac 三步握手，成功返回 (re_rand, 设备6字节MAC)。"""
    post_raw(s, base_url, "/webFac", b"SendSq.gch")              # 复位会话，预期 400
    post_raw(s, base_url, "/webFac", b"RequestFactoryMode.gch")  # 预期服务端主动断连
    st, body = post_raw(s, base_url, "/webFac", b"SendSq.gch?rand=0\r\n")
    if st != 200 or not isinstance(body, bytes) or not body.startswith(b"re_rand="):
        return None
    m = re.match(rb"re_rand=(\d+)&(\d+)&", body)
    if not m or len(body) < len(m.group(0)) + 6:
        return None
    dev_mac = body[-6:]
    return int(m.group(1)), dev_mac


def get_temp_telnet_creds(
    cred_pairs: list,
    onu_ip: str = "192.168.1.1",
    port: int = 8080,
    pc_mac: Optional[bytes] = None,
) -> Optional[Tuple[str, str]]:
    """走 webFac v3 流程获取临时 Telnet 账号密码，成功返回 (temp_user, temp_pass)。"""
    base_url = f"http://{onu_ip}:{port}"
    if pc_mac is None:
        pc_mac = detect_outbound_mac(onu_ip)
    print(f"[*] 本机出口网卡 MAC: {pc_mac.hex(':').upper()}")

    s = new_http_session()
    hs = handshake(s, base_url)
    if not hs:
        print("[-] webFac 握手失败，请确认光猫 8080 端口可达且支持 re_rand 协议")
        return None

    re_rand, dev_mac = hs
    hdr_map, mac_map = build_maps(set(dev_mac + pc_mac))
    words = [hdr_map[0], hdr_map[1], hdr_map[0], hdr_map[0x1687]]
    words += [mac_map[b] for b in dev_mac + pc_mac + pc_mac]
    sendinfo_plain = b"SendInfo.gch?info=22|" + b"".join(struct.pack("<I", w) for w in words)
    print(f"[*] 光猫设备 MAC: {dev_mac.hex(':').upper()}，SendInfo MAC 证明载荷已构造")

    key = None
    for u, p in cred_pairs:
        st, _ = post_raw(s, base_url, "/webFacEntry", aes_encrypt(key, sendinfo_plain)) if key else (None, None)
        if st != 200:
            # 首次请求或上一轮 401 导致会话失效 -> 重新握手刷新密钥
            s = new_http_session()
            hs = handshake(s, base_url)
            if not hs:
                print("[-] 重新握手失败")
                return None
            re_rand, _ = hs
            key = _xor_a5(KEY_POOL[re_rand % 60: re_rand % 60 + 24])
            st, _ = post_raw(s, base_url, "/webFacEntry", aes_encrypt(key, sendinfo_plain))
            if st != 200:
                print(f"[-] SendInfo MAC 校验被拒 (HTTP {st})，请检查本机是否直连光猫同一二层网段")
                return None

        cmd = f"CheckLoginAuth.gch?version50&user={u}&pass={p}".encode("utf-8")
        st, body = post_raw(s, base_url, "/webFacEntry", aes_encrypt(key, cmd))
        resp_txt = ""
        if st == 200 and isinstance(body, bytes) and body:
            try:
                resp_txt = aes_decrypt(key, body).decode("utf-8", errors="replace")
            except Exception:
                resp_txt = ""
        print(f"[*] 验证凭据 {u:<14} -> HTTP {st} {resp_txt.strip()[:40]}")

        if st == 200 and "FactoryMode.gch" in resp_txt:
            st2, body2 = post_raw(s, base_url, "/webFacEntry", aes_encrypt(key, b"FactoryMode.gch?mode=2&user=notused"))
            if st2 == 200 and isinstance(body2, bytes):
                out = aes_decrypt(key, body2).decode("utf-8", errors="replace")
                m = re.search(r"user=([^&\s\x00]+)&pass=([^&\s\x00]+)", out)
                if m:
                    creds = (m.group(1), m.group(2))
                    print(f"[+] 成功开启临时 Telnet! 临时账号: {creds[0]}  临时密码: {creds[1]}")
                    return creds
            print(f"[-] FactoryMode 开启失败: HTTP {st2}")
            return None
        time.sleep(0.3)
    return None


# ---------------- Telnet 客户端与永久固化逻辑 ----------------

class SimpleTelnet:
    def __init__(self, ip: str, port: int = 23, timeout: float = 10.0):
        self.s = socket.create_connection((ip, port), timeout=timeout)
        self.s.settimeout(3.0)
        self.buf = b""

    def read_until(self, markers: list, timeout: float = 8.0) -> bytes:
        end = time.time() + timeout
        while time.time() < end:
            for mk in markers:
                if mk in self.buf:
                    i = self.buf.index(mk) + len(mk)
                    out, self.buf = self.buf[:i], self.buf[i:]
                    return out
            try:
                d = self.s.recv(4096)
                if not d:
                    raise ConnectionError("远端关闭了 Telnet 连接")
                self.buf += d
            except socket.timeout:
                continue
        out, self.buf = self.buf, b""
        return out

    def send(self, line: str):
        self.s.sendall(line.encode("utf-8") + b"\r\n")

    def drain(self, wait: float = 1.5) -> bytes:
        time.sleep(wait)
        try:
            self.s.settimeout(0.6)
            while True:
                d = self.s.recv(4096)
                if not d:
                    break
                self.buf += d
        except (socket.timeout, TimeoutError):
            pass
        out, self.buf = self.buf, b""
        return out

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass


def build_solidify_cmds(telnet_user: str = "root", telnet_pass: str = "Zte521") -> list:
    return [
        "sendcmd 1 DB p TelnetCfg",
        "sendcmd 1 DB set TelnetCfg 0 Lan_Enable 1",
        "sendcmd 1 DB set TelnetCfg 0 Wan_Enable 0",
        f"sendcmd 1 DB set TelnetCfg 0 TS_UName {telnet_user}",
        f"sendcmd 1 DB set TelnetCfg 0 TS_UPwd {telnet_pass}",
        f"sendcmd 1 DB set TelnetCfg 0 TSLan_UName {telnet_user}",
        f"sendcmd 1 DB set TelnetCfg 0 TSLan_UPwd {telnet_pass}",
        "sendcmd 1 DB set TelnetCfg 0 Max_Con_Num 99",
        "sendcmd 1 DB set TelnetCfg 0 ExitTime 999999",
        "sendcmd 1 DB set TelnetCfg 0 InitSecLvl 3",
        "sendcmd 1 DB set TelnetCfg 0 CloseServerTime 9999999",
        "sendcmd 1 DB set TelnetCfg 0 Lan_EnableAfterOlt 1",
        "sendcmd 1 DB save",
    ]


def telnet_login(onu_ip: str, user: str, passwd: str) -> SimpleTelnet:
    t = SimpleTelnet(onu_ip)
    t.read_until([b"ogin:", b"sername:"], timeout=10)
    t.send(user)
    t.read_until([b"assword:"], timeout=6)
    t.send(passwd)
    hello = t.drain(2.0)
    print("  [Telnet]", hello.decode("utf-8", errors="replace").strip().replace("\n", " | ")[-160:])
    return t


def solidify_telnet(
    onu_ip: str,
    temp_creds: Tuple[str, str],
    telnet_user: str = "root",
    telnet_pass: str = "Zte521",
    do_reboot: bool = True,
):
    print("\n[*] 阶段 2: 使用临时账号登录 Telnet 并写入永久固化配置 ...")
    t = telnet_login(onu_ip, *temp_creds)
    for cmd in build_solidify_cmds(telnet_user, telnet_pass):
        t.send(cmd)
        out = t.drain(1.2)
        tail = out.split(cmd.encode("utf-8"), 1)[-1] if cmd.encode("utf-8") in out else out
        txt = tail.decode("utf-8", errors="replace").strip()
        print(f"  # {cmd}\n  {txt[:300]}")
    if do_reboot:
        t.send("reboot")
        time.sleep(1)
        print("[*] 已向光猫发送 reboot 指令，等待重启生效 ...")
    t.close()


def wait_port_open(ip: str, port: int = 23, timeout: int = 300) -> bool:
    print(f"[*] 等待 {ip}:{port} 重新开放 (最长 {timeout} 秒) ...")
    end = time.time() + timeout
    while time.time() < end:
        try:
            s = socket.create_connection((ip, port), timeout=3)
            s.close()
            return True
        except OSError:
            time.sleep(5)
    return False


def verify_permanent_telnet(onu_ip: str, telnet_user: str = "root", telnet_pass: str = "Zte521") -> bool:
    print(f"\n[*] 阶段 3: 光猫重启后验证永久 Telnet ({telnet_user}) ...")
    # 等待光猫先断网重启 (避免 reboot 尚未彻底断开旧端口时误判)
    time.sleep(15)
    if not wait_port_open(onu_ip, 23, timeout=300):
        print("[-] 23 端口超时未开放，固化可能未生效")
        return False

    # 光猫启动初期 23 端口可能连上即断，循环重试 6 次
    for attempt in range(6):
        time.sleep(10)
        try:
            t = telnet_login(onu_ip, telnet_user, telnet_pass)
            t.send("sendcmd 1 DB p TelnetCfg")
            out = t.drain(2.5).decode("utf-8", errors="replace")
            t.send("id")
            id_out = t.drain(1.5).decode("utf-8", errors="replace").strip()
            t.close()
            if "Lan_Enable" in out:
                print(f"[+] 验证通过! 当前身份: {id_out[-120:]}")
                return True
        except Exception as e:
            print(f"  [重试 {attempt + 1}/6] Telnet 服务仍在初始化: {e}")
    return False


def main():
    ap = argparse.ArgumentParser(description="中兴光猫 F7015TV3 webFac v3 (re_rand) 临时开启与永久固化工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name, desc in [("auto", "全自动获取临时账号 -> 写入永久固化 -> 重启并验证"), ("creds", "仅获取临时 Telnet 账号密码")]:
        p = sub.add_parser(name, help=desc)
        p.add_argument("-H", "--host", default="192.168.1.1", help="光猫 IP 地址 (默认: 192.168.1.1)")
        p.add_argument("-P", "--port", type=int, default=8080, help="webFac 端口 (默认: 8080)")
        p.add_argument("-u", "--user", default="telecomadmin", help="超级管理员用户名 (默认: telecomadmin)")
        p.add_argument(
            "-p", "--password",
            default=os.environ.get("ONU_SUPER_PASS", "nE7jA%5m"),
            help="超级管理员密码 (默认尝试出厂 nE7jA%%5m，也可设环境变量 ONU_SUPER_PASS)",
        )
        p.add_argument("--mac", default=None, help="手动指定本机网卡 MAC (默认自动探测出口网卡)")
        if name == "auto":
            p.add_argument("--telnet-user", default="root", help="固化后的 Telnet 用户名 (默认: root)")
            p.add_argument("--telnet-pass", default="Zte521", help="固化后的 Telnet 密码 (默认: Zte521，建议自定义强密码)")
            p.add_argument("--no-reboot", action="store_true", help="写入 DB save 后不自动重启光猫")

    args = ap.parse_args()
    pc_mac = parse_mac_str(args.mac) if args.mac else None
    cands = [(args.user, args.password)]
    if (args.user, args.password) != ("telecomadmin", "nE7jA%5m"):
        cands.append(("telecomadmin", "nE7jA%5m"))

    creds = get_temp_telnet_creds(cands, onu_ip=args.host, port=args.port, pc_mac=pc_mac)
    if not creds:
        sys.exit(1)

    if args.cmd == "auto":
        solidify_telnet(
            args.host,
            creds,
            telnet_user=args.telnet_user,
            telnet_pass=args.telnet_pass,
            do_reboot=not args.no_reboot,
        )
        if not args.no_reboot:
            ok = verify_permanent_telnet(args.host, args.telnet_user, args.telnet_pass)
            if not ok:
                print("[-] 自动验证未通过，请稍等 1 分钟后手动执行 telnet 192.168.1.1 检查")
                sys.exit(2)
            print(f"\n[SUCCESS] 永久 Telnet 固化完成! 连接地址: {args.host}:23  账号: {args.telnet_user}")


if __name__ == "__main__":
    main()
