> **本工具基于 Vibe Coding 辅助创作完成**

# TEWA 光猫配置文件解密工具 (仅测试了电信TEWA-1102G)

一个用于解密中国电信天翼网关 TEWA 系列光猫（如 TEWA-1102G）`db_user_cfg.xml` 配置文件的 Python 脚本。

## 背景说明
目前市面上常见的中兴光猫配置解密工具（如 `zte-config-utility`）往往无法解密较新的 TEWA 设备。这是因为其固件采用了一种独特的**双重嵌套混淆技术**：
1. **外层伪装**：文件头部伪装成标准的中兴 "Type 0" 格式（通常代表明文 Zlib 压缩），但实际的数据部分却被使用了 **AES-128-ECB** 加密，密钥为静态的 **16个 `\x00` (Null bytes)**。
2. **内层真实数据**：当移除外层的 AES 加密后，内部会暴露出**第二个**真实的中兴 Type 0 格式的头部，随后才是标准的 ZLIB 分块压缩数据。

本脚本可以优雅地同时处理这两层逻辑：绕过外层的 AES-ECB 伪装，并顺序解压内部所有的 ZLIB 数据块，最终为你提取出完整、可读的 XML 明文配置文件。

## 环境依赖
- Python 3.x
- `pycryptodomex` 库

安装所需的依赖包：
```bash
pip install pycryptodomex
```

## 使用方法

### 1. 文件结构准备
首先，请确保你已经从光猫导出了 `db_user_cfg.xml` 文件。
获取 `db_user_cfg.xml` 教程：https://www.right.com.cn/forum/thread-8265662-1-1.html （密码不必像链接内教程一样前面加telecomadmin）

将该文件与解密脚本 `tewa_decrypt.py` 放在同一个目录下。
获取脚本：https://github.com/qinglvsuan/TEWA-Config-Decryptor/releases
你的文件夹结构应该类似如下：
```text
某文件夹/
├── tewa_decrypt.py
└── db_user_cfg.xml
```

### 2. 执行解密
在该文件夹打开终端（命令提示符或 PowerShell），或使用 `cd` 命令切换到该脚本所在的目录。
然后在终端中执行以下命令进行解密：
```bash
python tewa_decrypt.py -i db_user_cfg.xml -o db_user_cfg_decrypted.xml
```

### 获取超级管理员密码
解密成功后，使用任何文本编辑器打开生成的 db_user_cfg_decrypted.xml 文件，搜索 `telecomadmin` 即可找到超级管理员的账号和密码。

```xml
<DM name="User" val="telecomadmin"/>
<DM name="Pass" val="你的密码会显示在这里"/>
```

## 免责声明
本工具仅供学习研究与个人设备维护使用。严禁用于非法用途，修改运营商提供的光猫配置可能违反您的宽带服务条款，如因操作不当导致设备损坏或断网，后果请自行承担。
