set sh=WScript.CreateObject("WScript.Shell")
WScript.Sleep 1000
sh.SendKeys "open 192.168.1.1{ENTER}"
WScript.Sleep 1000
sh.SendKeys "admin{ENTER}"
WScript.Sleep 1000
sh.SendKeys "Fh@无横杠全字母大写光猫MAC地址后六位{ENTER}"
WScript.Sleep 1000
sh.SendKeys "load_cli factory{ENTER}"
WScript.Sleep 1000
sh.SendKeys "show admin_name{ENTER}"
WScript.Sleep 1000
sh.SendKeys "show admin_pwd{ENTER}"
WScript.Sleep 1000
