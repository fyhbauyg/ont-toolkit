#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
H1s-3 光猫配置导出 —— 通过 Telnet 把 /config 打包传回本地。
流程：光猫端 tar+gzip → hexdump -C（canonical 十六进制）→ Telnet 回传 → 本地还原 tar.gz。
本机 busybox 的 hexdump 不支持 -e 自定义格式，只有 -C 可用，故按 -C 的固定行格式解析。
仅用于本人/已授权设备。导出文件含明文密码，注意保管。
v3.1：导出改用毫秒时间戳+同名序号，历史配置不再被覆盖。
"""
import socket, time, select, re, sys, os, datetime

IP = "192.168.1.1"
TL_USER, TL_PW = "root", "123456"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMP = "/tmp/cfg_export.tgz"
END = "ZENDZ9F3AZ"          # 结束标记（字母数字，回显里用变量拼接避免误触发）


def unique_export_path(directory, prefix, ext=".tar.gz"):
    """生成绝不覆盖的导出路径：毫秒时间戳；若同名已存在则追加 _2/_3..."""
    ms = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    base = "%s_%s" % (prefix, ms)
    path = os.path.join(directory, base + ext)
    n = 2
    while os.path.exists(path):
        path = os.path.join(directory, "%s_%d%s" % (base, n, ext))
        n += 1
    return path, os.path.basename(path)

def drain(s, t):
    buf = b""; end = time.time() + t
    while time.time() < end:
        r, _, _ = select.select([s], [], [], 0.15)
        if r:
            try:
                c = s.recv(65536)
            except Exception:
                break
            if not c:
                break
            buf += c
    return buf


def telnet_connect():
    s = socket.socket(); s.settimeout(3)
    s.connect((IP, 23)); s.settimeout(0.5)
    drain(s, 0.8)
    s.sendall((TL_USER + "\r\n").encode()); drain(s, 0.6)
    s.sendall((TL_PW + "\r\n").encode());  drain(s, 1.0)
    return s


def export(s, p):
    # 第 1 步：打包
    p("[·] 光猫端打包 /config（tar + gzip）...")
    s.sendall(("cd / && tar -czf %s config 2>/dev/null && echo PACKOK\r\n" % TMP).encode())
    r1 = drain(s, 5).decode("utf-8", "replace")
    if "PACKOK" not in r1:
        p("[!] 打包失败：%s" % r1[:300])
        return None
    p("[√] 打包完成")

    # 第 2 步：hexdump -C 输出，末尾用变量拼接结束标记
    cmd = "hexdump -C %s; echo; B=Z9F3A; echo ZEND${B}Z\r\n" % TMP
    s.sendall(cmd.encode())

    raw = b""; end_t = time.time() + 180; last = time.time()
    while time.time() < end_t:
        r, _, _ = select.select([s], [], [], 0.3)
        if r:
            try:
                c = s.recv(65536)
            except Exception:
                break
            if not c:
                break
            raw += c; last = time.time()
        elif time.time() - last > 4:
            break
        if END.encode() in raw:
            break
    text = raw.decode("utf-8", "replace")
    before_end = text.split(END)[0]

    # 解析 canonical 行：偏移 + 16 个字节 hex + |ASCII|
    # 形如：00000000  1f 8b 08 00 ...  |....|
    hexbytes = re.findall(r"^[0-9a-fA-F]{8}\s+((?:[0-9a-fA-F]{2}\s+){1,16})", before_end, re.M)
    data = bytearray()
    for h in hexbytes:
        data.extend(bytes.fromhex(h))
    p("[·] 解析出 %d 字节" % len(data))

    if len(data) < 1000:
        p("[!] 数据异常。片段：%s" % text[:400])
        return None
    if bytes(data[:2]) != b"\x1f\x8b":
        p("[!] gzip 魔数不对（%s），数据错位，放弃。" % bytes(data[:4]).hex())
        return None
    p("[√] 还原成功，gzip 头正确")
    return bytes(data)


def main():
    lines = []
    def p(msg=""):
        print(msg, flush=True); lines.append(msg)

    p("=" * 60)
    p(" 冬阳 H1s-3 光猫配置导出（按需备份）")
    p(" 仅用于本人/已授权设备 · 导出文件含明文密码，请勿外传")
    p("=" * 60)

    try:
        s = telnet_connect()
    except Exception as e:
        p("[!] Telnet 连接失败: %s" % e)
        p("    先双击【一键读超密_v1.0.0.bat】读取超密，确保 Telnet 已开。")
        return 2

    try:
        data = export(s, p)
    finally:
        try:
            s.sendall(("rm -f %s\r\nexit\r\n" % TMP).encode())
        except Exception:
            pass
        s.close()

    if not data:
        return 3

    path, name = unique_export_path(BASE_DIR, "H1s3光猫配置")
    with open(path, "wb") as f:
        f.write(data)
    p("")
    p("[√] 已导出并校验通过：%s（历史配置已保留）" % name)
    p("    大小 %d 字节。解压：tar -xzf \"%s\"" % (len(data), name))
    p("    内含 config/ 全目录（当前配置 lastgood.xml、默认配置、PPPoE、WiFi 等）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
