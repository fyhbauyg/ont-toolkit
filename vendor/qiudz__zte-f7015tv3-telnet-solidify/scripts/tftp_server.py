#!/usr/bin/env python3
"""极简高可靠 TFTP 接收服务器 v2（专用于光猫全分区无损备份）。

核心增强：
1. 支持 16 位块号 `65535 -> 0` 回绕（备份 >32MB 的大分区如 48MB `mtd9/10`、104MB `mtd11` 刚需！普通简易 TFTP 会在 32MB 处卡死或截断）；
2. 严格按期望块号去重 UDP 重传包（只补发 ACK 不重复写盘，确保镜像字节级精确）；
3. 接收完毕自动计算并追加写入 `SHA256SUMS.txt`。

用法：
  # 注意：69 端口在 Linux/macOS 下需 sudo，在 Windows 下请允许防火墙放行 Python
  python scripts/tftp_server.py --out-dir ./onu_backup
"""
import argparse
import hashlib
import os
import socket


def run_server(bind_ip: str, port: int, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((bind_ip, port))
    print(f"[*] TFTP 接收服务已启动 (UDP {bind_ip}:{port}) -> 保存目录: {os.path.abspath(out_dir)}", flush=True)

    while True:
        data, addr = sock.recvfrom(2048)
        opcode = int.from_bytes(data[:2], "big")
        if opcode != 2:  # 仅处理 WRQ (Write Request)
            continue

        filename = os.path.basename(data[2:].split(b"\x00")[0].decode("utf-8", errors="replace"))
        print(f"[>] 收到上传请求 WRQ: {filename} (来自 {addr[0]})", flush=True)

        ts = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        ts.settimeout(15.0)
        ts.sendto(b"\x00\x04\x00\x00", addr)  # ACK Block 0

        dest_path = os.path.join(out_dir, filename)
        sha256 = hashlib.sha256()
        expected = 1
        valid_blocks = dup_blocks = 0

        with open(dest_path, "wb") as f:
            while True:
                try:
                    pkt, peer = ts.recvfrom(1200)
                except socket.timeout:
                    print(f"[-] {filename}: 接收超时中断 (有效块={valid_blocks}, 重传去重={dup_blocks})", flush=True)
                    break

                if pkt[:2] == b"\x00\x03":  # DATA
                    blk = int.from_bytes(pkt[2:4], "big")
                    payload = pkt[4:]
                    if blk == expected:
                        f.write(payload)
                        sha256.update(payload)
                        valid_blocks += 1
                        expected = (expected + 1) & 0xFFFF  # 16-bit 块号回绕
                        if len(pkt) < 516:
                            ts.sendto(b"\x00\x04" + pkt[2:4], peer)
                            break
                    elif blk == ((expected - 1) & 0xFFFF):
                        dup_blocks += 1  # 对端未收到 ACK 触发的重传包，不重复落盘
                    else:
                        print(f"[!] {filename}: 忽略乱序块 {blk} (期望 {expected})", flush=True)
                    ts.sendto(b"\x00\x04" + pkt[2:4], peer)
                elif pkt[:2] == b"\x00\x05":  # ERROR
                    print(f"[-] {filename}: 对端返回错误 {pkt[4:]!r}", flush=True)
                    break

        total_bytes = os.path.getsize(dest_path)
        digest = sha256.hexdigest()
        with open(os.path.join(out_dir, "SHA256SUMS.txt"), "a", encoding="utf-8") as sf:
            sf.write(f"{digest}  {filename}  ({total_bytes} bytes)\n")

        print(
            f"[+] {filename} 完成: {total_bytes} bytes (有效块={valid_blocks}, 重传去重={dup_blocks}) SHA256={digest[:16]}...",
            flush=True,
        )
        ts.close()


def main():
    ap = argparse.ArgumentParser(description="支持 >32MB 块号回绕与去重的光猫备份专用 TFTP 服务器")
    ap.add_argument("--bind", default="0.0.0.0", help="绑定 IP (默认: 0.0.0.0)")
    ap.add_argument("--port", type=int, default=69, help="UDP 端口 (默认: 69)")
    ap.add_argument("--out-dir", default="./onu_backup", help="备份输出目录 (默认: ./onu_backup)")
    args = ap.parse_args()
    try:
        run_server(args.bind, args.port, args.out_dir)
    except KeyboardInterrupt:
        print("\n[*] TFTP 服务已停止")


if __name__ == "__main__":
    main()
