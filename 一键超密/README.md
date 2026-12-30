# 一键超密（Windows 本地版）

来源：本地桌面文件夹 `一键超密`，2026-12-30 原样收录进 ont-toolkit。
适用路线：烽火 / 电信天翼网关类光猫，网关 `192.168.1.1`，`telnetenable.cgi` 开 telnet → `admin` / `Fh@<MAC后6位>` → `load_cli factory` → `show admin_name` / `show admin_pwd`。

## 文件

| 文件 | 作用 |
|---|---|
| `查询MAC地址.bat` | `arp -a`，查看网关 MAC 地址 |
| `查询端口.bat` | 用浏览器打开 `http://192.168.1.1/cgi-bin/telnetenable.cgi?telnetenable=1&key=<MAC>` 开 telnet |
| `tel.bat` | 启动 `telnet.exe` 并调用 `tel.vbs` |
| `tel.vbs` | 用 SendKeys 自动在 telnet 窗口里输入登录、工厂模式与查超密命令 |

## 使用前必须先替换两处占位符

原始脚本里是占位文字，不是真实密钥：

1. `查询端口.bat`：把 `key=` 后面的 `无横杠全字母大写光猫MAC地址` 换成光猫真实 12 位 MAC（去掉冒号、横杠，全部大写，如 `AABBCCDDEEFF`）。
2. `tel.vbs`：把 `Fh@无横杠全字母大写光猫MAC地址后六位` 换成 `Fh@` + MAC 后 6 位（全部大写，如 `Fh@DDEEFF`）。

## 步骤

1. 运行 `查询MAC地址.bat`，找到 `192.168.1.1` 对应的物理地址。
2. 替换占位符后运行 `查询端口.bat`，确认浏览器返回 telnet 开启成功。
3. Windows 已启用「Telnet 客户端」可选功能。
4. 双击 `tel.bat`，等 VBS 自动输入；窗口里会显示 `admin_name` 和 `admin_pwd`。
5. 记录密码后关闭窗口。

## 注意

- 脚本写死网关 `192.168.1.1` 和登录名 `admin`，只适用于对应固件；不同型号/固件命令可能不同。
- `tel.vbs` 依赖 SendKeys 向前台窗口发键，运行期间不要切走焦点。
- 仅用于自有或已获管理权限的光猫。
