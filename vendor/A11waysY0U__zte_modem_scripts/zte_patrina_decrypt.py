#!/usr/bin/env python3

import sys, struct, hashlib, zlib
from pathlib import Path

DEFAULT_AES_KEY = "8cc72b05705d5c46f412af8cbed55aad"
DEFAULT_AES_IV  = "667b02a85c61c786def4521b060265e8"
FALLBACK_KEY    = "PON_Dkey"
FALLBACK_IV     = "PON_DIV"
MAGIC_STANDARD  = b"\x01\x02\x03\x04"
MAGIC_NESTED    = b"\x99\x99\x99\x99\x44\x44\x44\x44\x55\x55\x55\x55\xAA\xAA\xAA\xAA"


def sha256_key(password: str, length: int) -> bytes:
    return hashlib.sha256(password[:min(len(password), length)].encode()).digest()


def sha256_iv(password: str, length: int) -> bytes:
    return hashlib.sha256(password[:min(len(password), length)].encode()).digest()[:16]


def decrypt_aes(data: bytes, key: bytes, iv: bytes) -> bytes:
    from Crypto.Cipher import AES
    payload = data[12:]
    payload = payload[:len(payload) - len(payload) % 16]
    return AES.new(key, AES.MODE_CBC, iv).decrypt(payload)

def decrypt_crc(data: bytes) -> bytes:
    result = bytearray()
    off = 0
    while off >= 0 and off + 12 <= len(data):
        _, comp_sz, next_off = struct.unpack_from("<III", data, off)
        start = off + 14
        compressed = data[start:start + comp_sz - 2]
        try:
            result.extend(zlib.decompress(compressed, -zlib.MAX_WBITS))
        except zlib.error:
            pass
        off = next_off - 60
    return bytes(result)


def decrypt_youhua(data: bytes) -> bytes:
    return bytes(0xFF if b == 0 else b - 1 for b in data)


def indiv_md5(key: str) -> str:
    b = bytearray(33)
    b[:len(key.encode())] = key.encode()
    return hashlib.md5(b).hexdigest().lower()


def extract_key(paramtag: str) -> str:
    with open(paramtag, "rb") as f:
        f.seek(0x42)
        return f.read(32).decode("ascii", errors="ignore")


def decrypt(file_path: str, indiv_key: str = "") -> bytes:
    with open(file_path, "rb") as f:
        raw = f.read()
    if len(raw) < 60:
        raise ValueError("文件太小")

    data = raw
    while len(data) > 60 and data[0] != 0x3C:
        magic = data[:4]

        if magic == MAGIC_STANDARD:
            payload = data[60:]
            enc = data[7]
            if enc == 0:
                data = decrypt_crc(payload)
            elif enc == 4:
                k = indiv_md5(indiv_key) if indiv_key else DEFAULT_AES_KEY
                data = decrypt_aes(payload, sha256_key(k, 31), sha256_iv(DEFAULT_AES_IV, 31))
            else:
                data = decrypt_aes(payload, sha256_key(FALLBACK_KEY, 256), sha256_iv(FALLBACK_IV, 256))
                if indiv_key and len(indiv_key) > 64:
                    break

        elif len(data) >= 16 and data[:16] == MAGIC_NESTED:
            off = 0
            for i in range(15, len(data) - 12):
                if data[i:i+4] == MAGIC_STANDARD:
                    off = i; break
            data = data[off:] if off else b""

        elif data[0] == 0x3D:
            data = decrypt_youhua(data)
            break
        else:
            data = b""
    return data


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"用法: python {Path(sys.argv[0]).name} <配置文件> <密钥文件(paramtag)> [-o 输出文件]", file=sys.stderr)
        sys.exit(1)

    cfg = Path(sys.argv[1])
    key = Path(sys.argv[2])
    out = Path(sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "-o" else f"de_{cfg.name}")

    if not cfg.exists():
        print(f"[-] 文件不存在: {cfg}", file=sys.stderr); sys.exit(1)
    if not key.exists():
        print(f"[-] 文件不存在: {key}", file=sys.stderr); sys.exit(1)

    try:
        k = extract_key(str(key))
        print(f"[+] 密钥: {k}")
        result = decrypt(str(cfg), k)
        out.write_bytes(result)
        print(f"[+] 解密成功 ({len(result)} 字节) → {out}")
    except Exception as e:
        print(f"[-] 失败: {e}", file=sys.stderr); sys.exit(1)
