#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多厂商光猫引擎 ontkit 的统一命令行入口（零第三方依赖）。

用法：
  python ontkit_cli.py --help
  python ontkit_cli.py probe -H 192.168.1.1
  python ontkit_cli.py zte -H 192.168.1.1 -p 8080 --mode factory --enable-telnet
  python ontkit_cli.py fiberhome -H 192.168.1.1 -m AA:BB:CC:DD:EE:FF
  python ontkit_cli.py huawei -H 192.168.1.1

集成自 MIT 项目 Hut-hzf/ung220z-tool 的 ontkit 模块；AES 已改为内置纯 Python 实现。
仅限本人或已授权设备。
"""
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.argv[0] = "ontkit"
    try:
        runpy.run_module("ontkit", run_name="__main__")
    except SystemExit as e:
        sys.exit(e.code or 0)
