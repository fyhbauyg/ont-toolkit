#!/usr/bin/env python3
"""自动顺序备份中兴 F7015TV3 全部 MTD 分区与核心配置守护程序 cspd。

使用步骤：
  1. 先在另一个终端启动本仓库自带的 TFTP 接收服务：
     python scripts/tftp_server.py --out-dir ./onu_backup
  2. 运行本备份脚本（自动探测本机局域网 IP）：
     python scripts/backup_mtd_all.py -p "你的Telnet密码"
"""
import argparse
import os
import sys
import time

from zte_webfac_v3 import SimpleTelnet, detect_outbound_ip

# (光猫端路径, 备份保存文件名, F7015TV3 参考预期字节数[仅提示])
BACKUP_ITEMS = [
    ("/kmodule/bin/cspd", "cspd.bin", None),
    ("/dev/mtdblock1", "mtd1_uboot.bin", 0x300000),
    ("/dev/mtdblock3", "mtd3_parameter_tags.bin", 0x400000),
    ("/dev/mtdblock4", "mtd4_wlan.bin", 0x400000),
    ("/dev/mtdblock5", "mtd5_usercfg.bin", 0x800000),
    ("/dev/mtdblock6", "mtd6_framework.bin", 0x1000000),
    ("/dev/mtdblock7", "mtd7_framework1.bin", 0x1000000),
    ("/dev/mtdblock8", "mtd8_dbus.bin", 0x200000),
    ("/dev/mtdblock9", "mtd9_kernel1.bin", 0x3000000),
    ("/dev/mtdblock10", "mtd10_kernel2.bin", 0x3000000),
    ("/dev/mtdblock11", "mtd11_plugin_data.bin", 0x6800000),
    ("/dev/mtdblock12", "mtd12_rootfs1.bin", 0x2420000),
    ("/dev/mtdblock13", "mtd13_rootfs2.bin", 0x2A40000),
]


def main():
    ap = argparse.ArgumentParser(description="中兴 F7015TV3 全分区 TFTP 自动备份客户端")
    ap.add_argument("-H", "--host", default="192.168.1.1", help="光猫 IP (默认: 192.168.1.1)")
    ap.add_argument("-u", "--user", default="root", help="Telnet 用户名 (默认: root)")
    ap.add_argument(
        "-p", "--password",
        default=os.environ.get("ONU_TELNET_PASS", "Zte521"),
        help="Telnet 密码 (默认: Zte521，或设环境变量 ONU_TELNET_PASS)",
    )
    ap.add_argument("--local-ip", default=None, help="本机 TFTP 服务器局域网 IP (默认自动探测)")
    ap.add_argument("--out-dir", default="./onu_backup", help="本地备份目录，用于核对文件尺寸 (默认: ./onu_backup)")
    args = ap.parse_args()

    local_ip = args.local_ip or detect_outbound_ip(args.host)
    print(f"[*] 光猫地址: {args.host}  本机 TFTP 接收 IP: {local_ip}")

    t = SimpleTelnet(args.host)
    t.read_until([b"ogin:", b"sername:"], timeout=15)
    t.send(args.user)
    t.read_until([b"assword:"], timeout=8)
    t.send(args.password)
    t.drain(2.0)
    print("[+] Telnet 已登录，开始顺序上传分区镜像 (大分区可能耗时数分钟，请耐心等待) ...\n", flush=True)

    try:
        for src, name, expect_sz in BACKUP_ITEMS:
            print(f">>> 正在传输 {src} -> {name} ...", flush=True)
            t.send(f"tftp -p -l {src} -r {name} {local_ip}")
            t.read_until([b"/ #"], timeout=1800)
            local_file = os.path.join(args.out_dir, name)
            if os.path.exists(local_file):
                actual_sz = os.path.getsize(local_file)
                chk = ""
                if expect_sz is not None:
                    chk = " [尺寸匹配 OK]" if actual_sz == expect_sz else f" [注意: 实际 {actual_sz} != 参考 {expect_sz}]"
                print(f"    完成: {actual_sz} bytes{chk}", flush=True)
            else:
                print("    命令已返回 (若未在本地看到文件，请检查 tftp_server.py 是否已启动且本机防火墙放行 UDP 69/高端口)", flush=True)
            time.sleep(1.0)
    finally:
        t.close()

    print("\n[+] 全部分区备份流程执行完毕！请妥善保存备份目录与 SHA256SUMS.txt。")


if __name__ == "__main__":
    main()
