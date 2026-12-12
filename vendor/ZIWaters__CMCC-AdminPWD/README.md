#1、开启telnet，在浏览器中输入：

http://192.168.1.1/usr=CMCCAdmin&psw=aDm8H%25MdA&cmd=1&telnet.gch

或

http://192.168.1.1/getpage.gch?pid=1002&nextpage=tele_sec_tserver_t.gch （亲测该链接有效）

#2、在cmd中使用telnet连接光猫

telnet 192.168.1.1

CMCCAdmin

aDm8H%MdA

#3、修改管理员超级账号为 CMCCAdmin（可自定义）

sidbg 1 DB set DevAuthInfo 0 User CMCCAdmin

#4、修改管理员超级账号的密码 aDm8H%MdA（可自定义）

sidbg 1 DB set DevAuthInfo 0 Pass aDm8H%MdA

#5、记得最好保存下配置

sidbg 1 DB save

#改好以后就可以自由发挥了

#常用密码"CMCC-AdminPWD" 