#!/usr/bin/env python3
"""中兴 F7015TV3 未知超密场景：拔光纤离线全自动闭环固化脚本。

适用场景：
运营商 ITMS 已下发随机超密导致 `telecomadmin` 密码未知。
只需 **先拔掉光猫尾纤**，运行本脚本即可全自动完成：
  阶段 1: 使用光猫背板贴纸普通账号 (`useradmin`) 调 LuCI 接口触发恢复出厂（若已手动捅 Reset 孔可加 `--skip-reset` 跳过）
  阶段 2: 自动轮询等待光猫重启及 8080 端口 `webFac` 恢复就绪
  阶段 3: 用出厂默认超密 (`telecomadmin / nE7jA%5m` 等) 走 `webFac v3` 协议获取临时 Telnet
  阶段 4: 登录临时 Telnet 写入永久固化 `TelnetCfg`（含 `Lan_EnableAfterOlt=1` 防插回光纤后被关闭）并保存重启
  阶段 5: 重启后自动登录验证永久 Telnet Root 存活 -> 提示插回光纤自动恢复宽带下发！

用法：
  python scripts/auto_solidify_offline.py
  # 或指定自定义固化密码：
  python scripts/auto_solidify_offline.py --luci-pass "光猫背面默认密码" --telnet-pass "你的自定义Telnet密码"
"""
import argparse
import getpass
import re
import sys
import time
import traceback

import requests

import zte_webfac_v3 as wf

LOG_LINES = []


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    LOG_LINES.append(line)


def phase_1_factory_reset(onu_ip: str, luci_user: str, luci_pass: str, timeout: int = 240):
    """通过 80 端口 LuCI 普通用户触发软件恢复出厂。"""
    log("阶段 1/5: 通过 LuCI 接口触发恢复出厂设置 (等待网关响应) ...")
    end = time.time() + timeout
    last_err = None
    while time.time() < end:
        try:
            s = requests.Session()
            s.trust_env = False
            s.post(
                f"http://{onu_ip}/cgi-bin/luci/",
                data={"username": luci_user, "psd": luci_pass},
                timeout=10,
                allow_redirects=True,
            )
            if "sysauth" not in s.cookies:
                raise RuntimeError("LuCI 普通账号登录失败，请检查光猫背板贴纸上的默认密码是否正确")
            page = s.get(f"http://{onu_ip}/cgi-bin/luci/admin/settings/restore", timeout=10).text
            m = re.search(r"token:\s*'([a-f0-9]{16,64})'", page)
            if not m:
                raise RuntimeError("未在恢复页面提取到 CSRF token")
            r2 = s.post(
                f"http://{onu_ip}/cgi-bin/luci/admin/settings/doRestore",
                data={"token": m.group(1)},
                timeout=15,
            )
            log(f"doRestore 指令已发送 (HTTP {r2.status_code})，光猫将在 2~3 分钟内完成重置重启 ...")
            time.sleep(20)
            return
        except (OSError, requests.exceptions.RequestException, RuntimeError) as e:
            last_err = e
            if "登录失败" in str(e):
                raise
            time.sleep(5)
    raise RuntimeError(f"触发恢复出厂超时: {last_err}")


def phase_2_wait_webfac(onu_ip: str, port: int = 8080, timeout: int = 480):
    """等待光猫重置重启完成且 8080 webFac 握手恢复。"""
    log(f"阶段 2/5: 等待光猫重启并开放 {onu_ip}:{port} webFac 服务 (最长 {timeout // 60} 分钟) ...")
    end = time.time() + timeout
    n = 0
    while time.time() < end:
        n += 1
        try:
            s = wf.new_http_session()
            hs = wf.handshake(s, f"http://{onu_ip}:{port}")
            if hs:
                log(f"光猫工厂服务已就绪 (第 {n} 次探测, re_rand={hs[0]})")
                return
        except Exception:
            pass
        time.sleep(3)
    raise RuntimeError("等待光猫重启超时")


def phase_3_get_temp_creds(onu_ip: str, port: int = 8080, pc_mac=None):
    """使用各大运营商出厂默认超密轮询 webFac v3 获取临时 Telnet 账号。"""
    log("阶段 3/5: 执行 webFac v3 协议申请临时 Telnet 凭据 ...")
    default_supers = [
        ("telecomadmin", "nE7jA%5m"),    # 中国电信默认超密
        ("factorymode", "nE%jA@5b"),     # 中兴工厂备选账号
        ("CMCCAdmin", "aDm8H%MdA"),      # 中国移动默认超密
        ("CUAdmin", "CUAdmin"),          # 中国联通默认超密
        ("telecomadmin", "admintelecom"),
    ]
    for attempt in range(3):
        creds = wf.get_temp_telnet_creds(default_supers, onu_ip=onu_ip, port=port, pc_mac=pc_mac)
        if creds:
            log(f"成功拿到临时 Telnet 凭据: {creds[0]} / {creds[1]}")
            return creds
        log(f"  第 {attempt + 1} 轮尝试未果，5 秒后重试 ...")
        time.sleep(5)
    raise RuntimeError("所有出厂默认超密均被拒（请确认光纤已拔下且设备确实已完成恢复出厂）")


def main():
    ap = argparse.ArgumentParser(description="中兴 F7015TV3 拔光纤离线全自动 Telnet 固化脚本")
    ap.add_argument("-H", "--host", default="192.168.1.1", help="光猫管理 IP (默认: 192.168.1.1)")
    ap.add_argument("--luci-user", default="useradmin", help="光猫背板普通管理账号 (默认: useradmin)")
    ap.add_argument("--luci-pass", default=None, help="光猫背板普通管理密码 (不传则在运行时提示输入)")
    ap.add_argument("--skip-reset", action="store_true", help="已手动捅 Reset 孔恢复出厂，跳过阶段 1 软件重置")
    ap.add_argument("--telnet-user", default="root", help="固化后的永久 Telnet 用户名 (默认: root)")
    ap.add_argument("--telnet-pass", default="Zte521", help="固化后的永久 Telnet 密码 (默认: Zte521)")
    ap.add_argument("--mac", default=None, help="手动指定本机网卡 MAC (默认自动探测)")
    args = ap.parse_args()

    log("==========================================================")
    log("  中兴 F7015TV3 离线一键固化工具 (请确保【已拔下光纤】!)")
    log("==========================================================")

    pc_mac = wf.parse_mac_str(args.mac) if args.mac else wf.detect_outbound_mac(args.host)
    log(f"检测到本机出口网卡物理 MAC: {pc_mac.hex(':').upper()}")

    luci_pass = args.luci_pass
    if not args.skip_reset and not luci_pass:
        luci_pass = getpass.getpass("请输入光猫背面贴纸上的默认管理密码 (若已手动按 Reset 恢复出厂请直接回车跳过重置): ").strip()
        if not luci_pass:
            args.skip_reset = True

    ok = False
    try:
        if not args.skip_reset:
            phase_1_factory_reset(args.host, args.luci_user, luci_pass)
        else:
            log("阶段 1/5: 已选择跳过软件恢复出厂，直接等待光猫就绪 ...")

        phase_2_wait_webfac(args.host)
        creds = phase_3_get_temp_creds(args.host, pc_mac=pc_mac)

        log("阶段 4/5: 登录临时 Telnet 写入永久固化配置并保存重启 ...")
        wf.solidify_telnet(
            args.host,
            creds,
            telnet_user=args.telnet_user,
            telnet_pass=args.telnet_pass,
            do_reboot=True,
        )

        log(f"阶段 5/5: 等待重启并验证永久 Telnet ({args.telnet_user}) ...")
        ok = wf.verify_permanent_telnet(args.host, args.telnet_user, args.telnet_pass)
    except Exception as e:
        log(f"执行中止: {e}")
        traceback.print_exc()

    log("==========================================================")
    if ok:
        log(f"🎉 固化成功! 永久 Telnet ({args.host}:23, 账号 {args.telnet_user}) 已写入闪存。")
        log("👉 现在可以插回光纤了！等待 2~3 分钟运营商 OLT/ITMS 自动下发配置恢复上网，永久 Telnet 不会丢失。")
    else:
        log("❌ 固化流程未完全通过验证，请查看上方日志排查。")
    log("==========================================================")

    with open("固化结果.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(LOG_LINES) + "\n")


if __name__ == "__main__":
    main()
    if sys.stdin and sys.stdin.isatty():
        input("\n按回车键退出...")
