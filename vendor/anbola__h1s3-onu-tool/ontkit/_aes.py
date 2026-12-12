# -*- coding: utf-8 -*-
"""纯 Python AES-128-ECB 实现（零第三方依赖回退）。

仅用于 ontkit.zte_factory 的 webFac 协议加解密。
标准 AES-128：10 轮，S-box 查表，密钥扩展。
接口：ecb_encrypt(data, key) / ecb_decrypt(data, key)，data 由调用方补齐 16 字节。
"""

SBOX = bytes.fromhex(
    "637c777bf26b6fc53001672bfed7ab76"
    "ca82c97dfa5947f0add4a2af9ca472c0"
    "b7fd9326363ff7cc34a5e5f171d83115"
    "04c723c31896059a071280e2eb27b275"
    "09832c1a1b6e5aa0523bd6b329e32f84"
    "53d100ed20fcb15b6acbbe394a4c58cf"
    "d0efaafb434d338545f9027f503c9fa8"
    "51a3408f929d38f5bcb6da2110fff3d2"
    "cd0c13ec5f974417c4a77e3d645d1973"
    "60814fdc222a908846eeb814de5e0bdb"
    "e0323a0a4906245cc2d3ac629195e479"
    "e7c8376d8dd54ea96c56f4ea657aae08"
    "ba78252e1ca6b4c6e8dd741f4bbd8b8a"
    "703eb5664803f60e613557b986c11d9e"
    "e1f8981169d98e949b1e87e9ce5528df"
    "8ca1890dbfe6426841992d0fb054bb16"
)
INV_SBOX = bytes([SBOX.index(i) for i in range(256)])

RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _xtime(x):
    return ((x << 1) ^ 0x1B) & 0xFF if x & 0x80 else (x << 1) & 0xFF


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


def _expand_key(key):
    w = [list(key[i * 4:(i + 1) * 4]) for i in range(4)]
    for i in range(4, 44):
        t = w[i - 1][:]
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [SBOX[b] for b in t]
            t[0] ^= RCON[i // 4 - 1]
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(11)]


def _add_round_key(s, rk):
    return bytes(a ^ b for a, b in zip(s, rk))


def _sub(s, box):
    return bytes(box[b] for b in s)


def _shift_rows(s):
    # 状态按列优先：s[r + 4*c]，第 r 行左移 r 字节
    out = bytearray(16)
    for r in range(4):
        for c in range(4):
            out[r + 4 * c] = s[r + 4 * ((c + r) % 4)]
    return bytes(out)


def _inv_shift_rows(s):
    out = bytearray(16)
    for r in range(4):
        for c in range(4):
            out[r + 4 * c] = s[r + 4 * ((c - r) % 4)]
    return bytes(out)


def _mix_columns(s):
    out = bytearray(16)
    for c in range(4):
        a = s[4 * c:4 * c + 4]
        out[4 * c] = _mul(a[0], 2) ^ _mul(a[1], 3) ^ a[2] ^ a[3]
        out[4 * c + 1] = a[0] ^ _mul(a[1], 2) ^ _mul(a[2], 3) ^ a[3]
        out[4 * c + 2] = a[0] ^ a[1] ^ _mul(a[2], 2) ^ _mul(a[3], 3)
        out[4 * c + 3] = _mul(a[0], 3) ^ a[1] ^ a[2] ^ _mul(a[3], 2)
    return bytes(out)


def _inv_mix_columns(s):
    out = bytearray(16)
    for c in range(4):
        a = s[4 * c:4 * c + 4]
        out[4 * c] = _mul(a[0], 14) ^ _mul(a[1], 11) ^ _mul(a[2], 13) ^ _mul(a[3], 9)
        out[4 * c + 1] = _mul(a[0], 9) ^ _mul(a[1], 14) ^ _mul(a[2], 11) ^ _mul(a[3], 13)
        out[4 * c + 2] = _mul(a[0], 13) ^ _mul(a[1], 9) ^ _mul(a[2], 14) ^ _mul(a[3], 11)
        out[4 * c + 3] = _mul(a[0], 11) ^ _mul(a[1], 13) ^ _mul(a[2], 9) ^ _mul(a[3], 14)
    return bytes(out)


def ecb_encrypt(data, key):
    assert len(key) == 16 and len(data) % 16 == 0
    rks = _expand_key(key)
    out = bytearray()
    for off in range(0, len(data), 16):
        s = _add_round_key(data[off:off + 16], rks[0])
        for r in range(1, 10):
            s = _mix_columns(_shift_rows(_sub(s, SBOX)))
            s = _add_round_key(s, rks[r])
        s = _add_round_key(_shift_rows(_sub(s, SBOX)), rks[10])
        out += s
    return bytes(out)


def ecb_decrypt(data, key):
    assert len(key) == 16 and len(data) % 16 == 0
    rks = _expand_key(key)
    out = bytearray()
    for off in range(0, len(data), 16):
        s = _add_round_key(data[off:off + 16], rks[10])
        for r in range(9, 0, -1):
            s = _inv_mix_columns(_add_round_key(_sub(_inv_shift_rows(s), INV_SBOX), rks[r]))
        s = _add_round_key(_sub(_inv_shift_rows(s), INV_SBOX), rks[0])
        out += s
    return bytes(out)
