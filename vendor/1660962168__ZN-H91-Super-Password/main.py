import requests
import binascii
import os
import random
import time
import telnetlib
import re
import sys
import tarfile
import shutil
import warnings
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

# 忽略 telnetlib 弃用警告
warnings.filterwarnings("ignore", category=DeprecationWarning)

# ================= ⚙️ 配置区域 =================
HOST = "192.168.1.1"
BASE_URL = f"http://{HOST}"

# Web 登录账号 (普通用户)
WEB_USER = "user" #修改成你的光猫账号
WEB_PASS = "86e6a4e6" #修改成你的光猫密码

# Telnet 登录账号 (脚本内置) 无需修改
TELNET_USER = "user"
TELNET_PASS = "nE7jA%5m"

# 文件路径配置
LOCAL_TAR_FILE = "config_file.tar.gz"
EXTRACT_DIR = "./extracted_config_tmp"
REMOTE_FILE_PATH = "/tmp/config_file.tar.gz"

# ================= 🛠️ 工具函数 =================

def encrypt_pwd(pwd):
    """AES 加密"""
    key_str = "".join([format(ord(c), 'x').zfill(2) if ord(c) < 16 else format(ord(c), 'x') for c in pwd])
    key_bytes = binascii.unhexlify(key_str.ljust(64, '0')[:64])
    iv_bytes = os.urandom(16)
    cipher = AES.new(key_bytes, AES.MODE_CBC, iv_bytes)
    ciphertext = cipher.encrypt(pad(pwd.encode('utf-8'), AES.block_size))
    return (binascii.hexlify(iv_bytes) + binascii.hexlify(ciphertext)).decode('utf-8').lower()

def parse_xml_value(xml_content, key_name):
    """正则提取 XML 值"""
    pattern = f'<Value Name="{key_name}" Value="(.*?)"'
    matches = re.findall(pattern, xml_content)
    return [m for m in matches if m and not m.startswith("00,00")]

# ================= 1️⃣ Web 任务模块 =================

def step1_web_tasks():
    print("\n[STEP 1] 执行 Web 鉴权与配置生成...")
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Origin": BASE_URL,
        "Connection": "keep-alive"
    })

    def post(name, path, referer, data):
        try:
            s.headers["Referer"] = f"{BASE_URL}{referer}"
            resp = s.post(f"{BASE_URL}{path}", data=data, timeout=5)
            if "SUCCESS" in resp.text or "success" in resp.text:
                print(f"    [+] {name}: 成功")
                return resp
            print(f"    [-] {name}: 失败 (响应异常)")
            return None
        except Exception as e:
            print(f"    [-] {name}: 异常 - {e}")
            return None

    # 1. 登录
    login_data = {
        "mode_name": "/boaform/web_login_exe",
        "nonedata": str(random.random()),
        "web_login_name": WEB_USER,
        "web_login_password": encrypt_pwd(WEB_PASS)
    }
    resp = post("Web登录", "/boaform/web_login_exe.cgi", "/webcmcc/index.html", login_data)
    if not resp: return False
    
    if "Token" in resp.headers:
        s.headers["Token"] = resp.headers["Token"]
        print(f"    [+] Token 获取成功: {resp.headers['Token'][:10]}...")

    # 2. 开启 Telnet
    telnet_data = {
        "mode_name": "/boaform/set_telenet_enabled_mod",
        "nonedata": str(random.random()),
        "telenet_enabled": "1",
        "user_name": TELNET_USER,
        "user_password": TELNET_PASS
    }
    post("开启Telnet", "/boaform/set_telenet_enabled_mod.cgi", "/webcmcc/telnet.html", telnet_data)

    # 3. 生成配置文件
    config_data = {
        "mode_name": "/boaform/web_config_file_export",
        "nonedata": str(random.random()),
        **{str(i): c for i, c in enumerate("none:noned")}
    }
    res = post("生成配置文件", "/boaform/web_config_file_export.cgi", f"/webcmcc/config_upgrade.html?{int(time.time())}", config_data)
    return True if res else False

# ================= 2️⃣ Telnet 下载模块 =================

def step2_telnet_download():
    print("\n[STEP 2] 通过 Telnet 下载配置文件...")
    
    # 连接重试逻辑优化
    tn = None
    for i in range(1, 4):
        try:
            print(f"    [*] 尝试连接 Telnet ({i}/3)...")
            tn = telnetlib.Telnet(HOST, timeout=10)
            break
        except Exception as e:
            print(f"    [-] 连接尝试失败: {e}")
            if i < 3:
                print("    [*] 等待 5 秒后重试...")
                time.sleep(5)
    
    if not tn:
        print("    [-] ❌ 无法连接 Telnet。")
        print("    💡 提示: 请尝试重启光猫，因为之前的连接可能未正常断开，导致连接数占满。")
        return False

    try:
        # 1. 登录
        # 匹配 ogin: (忽略大小写)
        tn.read_until(b"ogin:")
        tn.write(TELNET_USER.encode('ascii') + b"\n")
        
        # 匹配 assword: (忽略大小写)
        tn.read_until(b"assword:")
        tn.write(TELNET_PASS.encode('ascii') + b"\n")
        
        # 2. 检查登录结果
        # [关键修复] 使用 rb 前缀避免 SyntaxWarning
        # rb"\$ " 匹配 $ 提示符, rb"\# " 匹配 # 提示符
        idx, _, _ = tn.expect([rb"\$ ", rb"\# "], timeout=5)
        if idx == -1:
            print("    [-] Telnet 登录失败 (超时或密码错误)")
            return False
        print("    [+] Telnet 登录成功")

        # 3. 检查文件并清空缓冲区
        tn.write(f"ls -l {REMOTE_FILE_PATH}\n".encode())
        # [关键修复] 使用 rb
        idx, _, res_bytes = tn.expect([rb"\$ ", rb"\# "], timeout=5)
        if b"No such file" in res_bytes:
            print("    [-] 错误：光猫未生成配置文件，请重试 Step 1。")
            return False
            
        time.sleep(1)
        tn.read_very_eager() # 清空缓冲区

        # 4. 使用 od 命令传输
        print("    [*] 正在下载文件 (Hex Dump 模式)...")
        cmd = f"od -v -A n -t x1 {REMOTE_FILE_PATH}\n".encode()
        tn.write(cmd)
        
        # 读取直到下一个提示符 (给予充足超时时间)
        # [关键修复] 使用 rb
        _, _, raw_data = tn.expect([rb"\$ ", rb"\# "], timeout=120)
        
        # 5. 数据解码
        print("    [*] 下载完成，正在解码...")
        decoded_str = raw_data.decode(errors='ignore')
        hex_stream = ""
        valid_hex = set("0123456789abcdefABCDEF")
        
        for line in decoded_str.splitlines():
            line = line.strip().replace(" ", "")
            if not line or "od-v" in line or "$" in line or "#" in line:
                continue
            # 简单校验是否纯Hex
            if all(c in valid_hex for c in line):
                hex_stream += line

        if not hex_stream:
            print("    [-] 未提取到有效数据。")
            return False

        # 6. 保存文件
        with open(LOCAL_TAR_FILE, "wb") as f:
            f.write(binascii.unhexlify(hex_stream))
        
        print(f"    [+] 文件已保存: {os.path.abspath(LOCAL_TAR_FILE)}")
        print(f"    [+] 文件大小: {len(hex_stream)//2} bytes")
        return True

    except Exception as e:
        print(f"    [-] Telnet 操作异常: {e}")
        return False
    finally:
        if tn: tn.close()

# ================= 3️⃣ 分析结果模块 =================

def step3_analyze_results():
    print("\n[STEP 3] 解压并提取密码...")
    
    if not os.path.exists(LOCAL_TAR_FILE):
        print("    [-] 错误: 找不到本地配置文件。")
        return

    # 1. 解压
    try:
        if os.path.exists(EXTRACT_DIR):
            shutil.rmtree(EXTRACT_DIR)
        with tarfile.open(LOCAL_TAR_FILE, "r:gz") as tar:
            tar.extractall(path=EXTRACT_DIR)
    except Exception as e:
        print(f"    [-] 解压失败: {e}")
        return

    # 2. 搜索配置文件
    target_xml = None
    for root, _, files in os.walk(EXTRACT_DIR):
        for f in files:
            if f in ["lastgood.xml", "config.xml"]:
                target_xml = os.path.join(root, f)
                break
        if target_xml: break
    
    if not target_xml:
        print("    [-] 未找到 lastgood.xml 或 config.xml。")
        return

    # 3. 提取并显示
    try:
        with open(target_xml, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            
        print("🔐  破解结果展示  🔐")
        
        # 超级密码
        super_users = parse_xml_value(content, "aucTeleAccountName")
        super_pass = parse_xml_value(content, "aucTeleAccountPassword")
        
        print(f"\n【 光猫超级管理员 】")
        if super_users and super_pass:
            print(f"   ★ 账号: {super_users[0]}")
            print(f"   ★ 密码: {super_pass[0]}")
        else:
            print("   [-] 未找到相关字段")

        # 宽带密码
        bb_users = parse_xml_value(content, "aucUsername")
        bb_pass = parse_xml_value(content, "aucPassword")
        
        print(f"\n【 宽带拨号 (PPPoE) 】")
        unique_entries = []
        seen = set()
        if bb_users:
            for i, u in enumerate(bb_users):
                if u not in seen:
                    p = bb_pass[i] if i < len(bb_pass) else "N/A"
                    unique_entries.append((u, p))
                    seen.add(u)
            
            for u, p in unique_entries:
                print(f"   • 账号: {u:<15} | 密码: {p}")
            print(f"超级密码与宽带密码均已提取完毕，剩余文件可自行探索，路径：{EXTRACT_DIR}")
        else:
            print("   [-] 未找到宽带信息")
    except Exception as e:
        print(f"    [-] 分析文件出错: {e}")

# ================= 🚀 主程序入口 =================

if __name__ == "__main__":
    print(f"[*] 开始对光猫 {HOST} 进行全自动化获取...")
    
    # 1. Web 任务
    if step1_web_tasks():
        print("    [*] 等待 2 秒，确保后台生成文件...")
        time.sleep(2)
        
        # 2. 下载任务
        if step2_telnet_download():
            # 3. 分析任务
            step3_analyze_results()
            
    print("\n[*] 脚本执行完毕。")
