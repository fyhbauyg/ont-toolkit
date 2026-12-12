#!/usr/bin/env python3

import argparse
import sys
import logging
import struct
import http.client
import telnetlib
import time
import socket
import urllib.parse
from urllib.parse import parse_qs
from typing import List, Dict, Tuple, Optional

from Crypto.Cipher import AES

log = logging.getLogger("zte-auto")

def mod_pow(base: int, exp: int, mod: int) -> int:
    if mod in (1, -1):
        return 0
    result = 1
    b = base % mod
    if b < 0:
        b += mod
    while exp > 0:
        if exp & 1:
            result = (result * b) % mod
        exp >>= 1
        b = (b * b) % mod
    return result


def evaluate_alphabet(base_alphabet: bytes, base_len: int,
                      exp_val: int, mod_val: int) -> Dict[int, int]:
    m: Dict[int, int] = {}
    for i in range(base_len):
        b0 = base_alphabet[i]
        for j in range(base_len):
            b1 = base_alphabet[j]
            for k in range(base_len):
                b2 = base_alphabet[k]
                for l_ in range(base_len):
                    b3 = base_alphabet[l_]
                    val = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)
                    if mod_val == 0:
                        continue
                    mod_result = mod_pow(val, exp_val, mod_val)
                    m[mod_result] = val
    return m


_BASE_ALPHABET = b"abcdefghijklmnopqrstuvwxyz"
_BASE_LEN = len(_BASE_ALPHABET)
NONE_MAP: Dict[int, int] = evaluate_alphabet(_BASE_ALPHABET, _BASE_LEN, 0x1687, 0x7561)
BYTE_MAP: Dict[int, int] = evaluate_alphabet(_BASE_ALPHABET, _BASE_LEN, 1, 0x1687)

_KEY_POOL: bytes = bytes([
    0x9c, 0x33, 0x75, 0xd1, 0x1c, 0x42, 0x45, 0x37,
    0x18, 0x48, 0x91, 0x73, 0x17, 0x45, 0x79, 0x44,
    0x43, 0xd7, 0xd5, 0x73, 0x33, 0x54, 0x76, 0xd2,
    0xc5, 0xf1, 0x2c, 0x4f, 0x7a, 0xba, 0x61, 0xd9,
    0x5c, 0x69, 0xdf, 0x8c, 0xd2, 0x1c, 0xde, 0x3b,
    0x35, 0x2d, 0x2f, 0xe1, 0xde, 0x4c, 0x77, 0xf5,
    0x1a, 0x65, 0xd1, 0xfe, 0x18, 0x43, 0x8e, 0xa7,
    0x42, 0x08, 0x04, 0x78, 0xd5, 0xe4, 0xf3, 0x34,
    0xa4, 0xd3, 0xf2, 0x36, 0x47, 0x6d, 0x86, 0x9d,
    0x42, 0x65, 0x13, 0x42, 0xdc, 0x42, 0x99, 0x48,
    0xdc, 0x67, 0x9f, 0x9e, 0xdc, 0x46, 0x37, 0x5f,
    0x84, 0x9f, 0x6f, 0x76, 0xce, 0x79, 0x4f, 0x49,
])


def generate_aes_key(offset: int):
    if offset < 0 or offset >= len(_KEY_POOL):
        raise ValueError(f"aes key offset out of range: {offset}")
    end = offset + 0x18
    if end > len(_KEY_POOL):
        end = len(_KEY_POOL)
    key_data = bytearray(end - offset)
    for i in range(len(key_data)):
        key_data[i] = _KEY_POOL[offset + i] ^ 0xa5
    length = len(key_data)
    if length not in (16, 24, 32):
        raise ValueError(f"invalid aes key length: {length}")
    return AES.new(bytes(key_data), AES.MODE_ECB)


def encrypt_aes(cipher_obj, data: bytes) -> bytes:
    block_size = cipher_obj.block_size
    padded = _zero_pad(data, block_size)
    return cipher_obj.encrypt(padded)


def decrypt_aes(cipher_obj, data: bytes) -> bytes:
    block_size = cipher_obj.block_size
    if len(data) % block_size != 0:
        raise ValueError("ciphertext length not multiple of block size")
    decrypted = cipher_obj.decrypt(data)
    return decrypted.rstrip(b'\x00')


def _zero_pad(data: bytes, block_size: int) -> bytes:
    padding = block_size - len(data) % block_size
    if padding == block_size:
        return data
    return data + b'\x00' * padding


def create_payload_array(server_seed: bytes, client_mac: bytes) -> List[int]:
    indices: List[int] = [
        NONE_MAP[0], NONE_MAP[1], NONE_MAP[0], NONE_MAP[0x1687],
    ]
    buf = server_seed + client_mac + client_mac
    for b in buf:
        indices.append(BYTE_MAP[b])
    return indices


def build_payload_string(indices: List[int]) -> str:
    payload = bytearray(len(indices) * 4)
    for i, v in enumerate(indices):
        struct.pack_into('<I', payload, i * 4, v & 0xFFFFFFFF)
    return f"SendInfo.gch?info={len(indices)}|{payload.decode('latin-1')}"


def verify_do_check_client(data: List[int], client_mac: bytes,
                           time_val: int, server_seed: bytes) -> bool:
    MOD_VAL = 0x7561
    EXP_VAL = 0x1687
    if len(data) < 4:
        return False
    mod_exps: List[int] = []
    for i in range(4):
        v = data[i] % MOD_VAL
        if v < 0:
            v += MOD_VAL
        mod_exps.append(mod_pow(v, EXP_VAL, MOD_VAL))
    c_key1 = mod_exps[1] + mod_exps[0] * time_val
    c_key2 = mod_exps[3] + mod_exps[2] * time_val
    remaining = data[4:]
    if len(remaining) < 6 or c_key2 == 0:
        return False
    decrypted = bytearray(len(remaining))
    for i, v in enumerate(remaining):
        b = v % c_key2
        if b < 0:
            b += c_key2
        decrypted[i] = mod_pow(b, c_key1, c_key2) & 0xFF
    if bytes(decrypted[:6]) != server_seed:
        return False
    decrypted_bytes = bytes(decrypted)
    for i in range(len(decrypted_bytes) - 5):
        if decrypted_bytes[i:i + 6] == client_mac:
            return True
    return False


def parse_mac(mac_str: str) -> bytes:
    if not mac_str:
        raise ValueError("no mac provided")
    cleaned = mac_str.replace(":", "").replace("-", "")
    if len(cleaned) != 12:
        raise ValueError(f"invalid mac: {mac_str}")
    return bytes.fromhex(cleaned)


def post(host_url: str, path: str, body: bytes,
         conn: "http.client.HTTPConnection | None" = None) -> bytes:
    parsed = urllib.parse.urlparse(host_url.rstrip("/"))
    host = parsed.hostname or "192.168.1.1"
    port = parsed.port or 80
    full_url = host_url.rstrip("/") + path
    log.info("POST %s (len=%d)", full_url, len(body))

    own_conn = conn is None
    if own_conn:
        conn = http.client.HTTPConnection(host, port, timeout=10)
    try:
        headers = {
            "Content-Type": "text/plain",
            "User-Agent": "Go-http-client/1.1",
            "Accept-Encoding": "gzip",
            "Host": f"{host}:{port}",
        }
        conn.request("POST", path, body=body, headers=headers)
        resp = conn.getresponse()
        resp_body = resp.read()

        log.info("HTTP %d, body_len=%d", resp.status, len(resp_body))
        if resp_body:
            truncated = resp_body[:120].decode("latin-1", errors="replace")
            if len(resp_body) > 120:
                truncated += "..."
            log.info("response: %r", truncated)

        if resp.status != 200:
            raise RuntimeError(f"http code err {resp.status}")
        return resp_body
    except (http.client.RemoteDisconnected, ConnectionResetError,
            ConnectionAbortedError, BrokenPipeError):
        raise RuntimeError("connection closed by device (ignorable)")
    finally:
        if own_conn:
            conn.close()


def get_telnet_credentials(host: str, mac: bytes,
                           username: str, password: str) -> Tuple[str, str]:
    
    host_url = host
    if not host_url.startswith("http://") and not host_url.startswith("https://"):
        host_url = "http://" + host_url

    log.info("===== 阶段 1: 工厂模式握手 =====")
    log.info("目标: %s", host_url)

    for body, label in [
        (b"SendSq.gch", "SendSq"),
        (b"RequestFactoryMode.gch", "RequestFactoryMode"),
    ]:
        try:
            post(host_url, "/webFac", body)
        except Exception as e:
            log.debug("%s: %s", label, e)

    resp = post(host_url, "/webFac", b"SendSq.gch?rand=0\r\n")
    if len(resp) < 8 or resp[:8] != b"re_rand=":
        raise RuntimeError("rsp body err")

    rest = resp[8:].decode("latin-1")
    fields = rest.split("&")
    if len(fields) < 3:
        raise RuntimeError("body content err")

    re_rand = int(fields[0].strip())
    int(fields[1].strip())
    server_seed = resp[-6:]

    key_offset = re_rand % 60
    if key_offset < 0:
        key_offset += 60
    log.info("re_rand=%d, key_offset=%d", re_rand, key_offset)

    aes_cipher = generate_aes_key(key_offset)
    indices = create_payload_array(server_seed, mac)
    if not verify_do_check_client(indices, mac, key_offset, server_seed):
        raise RuntimeError("verify err")
    log.info("验证通过")

    parsed = urllib.parse.urlparse(host_url.rstrip("/"))
    entry_conn = http.client.HTTPConnection(
        parsed.hostname or "192.168.1.1", parsed.port or 80, timeout=10)

    telnet_user = telnet_pass = None
    try:
        payload_str = build_payload_string(indices)
        post(host_url, "/webFacEntry",
             encrypt_aes(aes_cipher, payload_str.encode()), conn=entry_conn)

        cred_str = f"CheckLoginAuth.gch?version50&user={username}&pass={password}"
        resp2 = post(host_url, "/webFacEntry",
                     encrypt_aes(aes_cipher, cred_str.encode()), conn=entry_conn)

        decrypted = decrypt_aes(aes_cipher, resp2).decode("latin-1", errors="replace")
        if not decrypted.startswith("FactoryMode.gch"):
            raise RuntimeError(f"unexpected response: {decrypted!r}")

        factory_cmd = "FactoryMode.gch?mode=2&user=notused"
        resp3 = post(host_url, "/webFacEntry",
                     encrypt_aes(aes_cipher, factory_cmd.encode()), conn=entry_conn)
        decrypted3 = decrypt_aes(aes_cipher, resp3).decode("latin-1", errors="replace")
        log.info("FactoryMode 响应: %r", decrypted3)

        if "?" in decrypted3:
            params = parse_qs(decrypted3[decrypted3.index("?") + 1:])
            telnet_user = params.get("user", [None])[0]
            telnet_pass = params.get("pass", [None])[0]
    finally:
        entry_conn.close()

    if not telnet_user or not telnet_pass:
        raise RuntimeError("未能获取 Telnet 凭证")

    log.info("临时 Telnet 凭证: user=%r pass=%r", telnet_user, telnet_pass)
    return telnet_user, telnet_pass


def configure_permanent_account(host_ip: str, telnet_user: str,
                                telnet_pass: str) -> None:
    
    NEW_USER = "root"
    NEW_PASS = "Zte521"

    log.info("===== 阶段 2: Telnet 配置永久账户 =====")
    log.info("连接 %s:23 ...", host_ip)

    tn = telnetlib.Telnet(host_ip, timeout=10)
    try:
        tn.read_until(b"login: ", timeout=8)
        tn.write(telnet_user.encode("ascii") + b"\n")
        time.sleep(0.3)

        tn.read_until(b"Password: ", timeout=8)
        tn.write(telnet_pass.encode("ascii") + b"\n")
        time.sleep(0.5)
        log.info("Telnet 登录成功!")

        commands = [
            ("查看当前配置", "sendcmd 1 DB p TelnetCfg"),
            ("启用局域网 Telnet", "sendcmd 1 DB set TelnetCfg 0 Lan_Enable 1"),
            ("设置主用户名", f"sendcmd 1 DB set TelnetCfg 0 TS_UName {NEW_USER}"),
            ("设置局域网用户名", f"sendcmd 1 DB set TelnetCfg 0 TSLan_UName {NEW_USER}"),
            ("设置主密码", f"sendcmd 1 DB set TelnetCfg 0 TS_UPwd {NEW_PASS}"),
            ("设置局域网密码", f"sendcmd 1 DB set TelnetCfg 0 TSLan_UPwd {NEW_PASS}"),
            ("最大连接数", "sendcmd 1 DB set TelnetCfg 0 Max_Con_Num 999999"),
            ("WAN 网页链接到 Telnet", "sendcmd 1 DB set TelnetCfg 0 WanWebLinkToTS 1"),
            ("超时时间", "sendcmd 1 DB set TelnetCfg 0 ExitTime 99999999"),
            ("安全级别", "sendcmd 1 DB set TelnetCfg 0 InitSecLvl 3"),
            ("关闭服务器时间", "sendcmd 1 DB set TelnetCfg 0 CloseServerTime 99999999"),
            ("OLT 后仍启用 LAN Telnet", "sendcmd 1 DB set TelnetCfg 0 Lan_EnableAfterOlt 1"),
            ("普通账户提权", "sendcmd 1 DB set DevAuthInfo 1 Level 1"),
            ("保存配置", "sendcmd 1 DB save"),
        ]

        for label, cmd in commands:
            log.info("执行: %s", label)
            tn.write(cmd.encode("ascii") + b"\n")
            time.sleep(0.4)
            try:
                output = tn.read_very_eager().decode("utf-8", errors="ignore")
                for line in output.splitlines():
                    if line.strip():
                        log.debug("  <- %s", line.strip())
            except Exception:
                pass

        # 重启
        log.info("配置已保存，正在重启光猫...")
        tn.write(b"reboot\n")
        time.sleep(3)

    finally:
        tn.close()

    log.info("===== 完成 =====")
    log.info("普通用户已提权")
    log.info("光猫正在重启，请等待 2-3 分钟后使用以下账号 Telnet 登录:")
    log.info("   IP:   %s", host_ip)
    log.info("   用户: %s", NEW_USER)
    log.info("   密码: %s", NEW_PASS)



def main() -> None:
    parser = argparse.ArgumentParser(
        description="ZTE 光猫一键开永久 root/Zte521 账户"
    )
    parser.add_argument("--host", required=True,
                        help="光猫地址 (通常为 192.168.1.1:80)")
    parser.add_argument("--username", default="CMCCAdmin",
                        help="光猫 Web 管理员用户名 (移动默认: CMCCAdmin)")
    parser.add_argument("--password", default="aDm8H%MdA",
                        help="光猫 Web 管理员密码 (移动默认: aDm8H%%MdA)")
    parser.add_argument("--mac", required=True,
                        help="自己电脑的 MAC 地址")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="详细输出")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="[zte-auto] %(message)s"
    )

    mac = parse_mac(args.mac)
    log.info("MAC: %s", ":".join(f"{b:02x}" for b in mac))

    host_ip = args.host.split(":")[0] if ":" in args.host else args.host
    if host_ip.startswith("http://"):
        host_ip = host_ip[7:]
    elif host_ip.startswith("https://"):
        host_ip = host_ip[8:]

    try:
        telnet_user, telnet_pass = get_telnet_credentials(
            args.host, mac, args.username, args.password)

        configure_permanent_account(host_ip, telnet_user, telnet_pass)

    except Exception as e:
        log.error("失败: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
