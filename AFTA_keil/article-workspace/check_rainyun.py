#!/usr/bin/env python3
"""Check RainYun API and alternative access methods."""
import paramiko, json

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('183.66.27.22', port=31974, username='root', password='8yAmQYcS8wnLLXuv',
            timeout=15, look_for_keys=False, allow_agent=False)

def run(cmd):
    s, o, e = ssh.exec_command(cmd, timeout=15)
    ec = o.channel.recv_exit_status()
    return o.read().decode('utf-8','replace')

# 1. Check what 183.66.27.22:80 returns (it gave 302)
print("=== 183.66.27.22:80 的 302 跳转到哪里？ ===")
print(run("curl -sL --connect-timeout 5 http://183.66.27.22:80 -o /dev/null -w '最终: %{http_code} %{url_effective}\\n' 2>/dev/null")[:300])
print(run("curl -sI --connect-timeout 5 http://183.66.27.22:80 2>/dev/null | head -20")[:500])

# 2. Check if there's a RainYun directory or config
print("\n=== 查找 RainYun 配置 ===")
for p in ["/etc/rainyun", "/usr/local/rainyun", "/opt/rainyun", "/root/.rainyun", "/etc/cloud"]:
    print(f"  {p}: {run(f'ls -la {p} 2>/dev/null || echo not found').strip()[:200]}")

print("\n=== cloud-init 配置 ===")
print(run("cat /etc/cloud/cloud.cfg 2>/dev/null | head -30 || echo not found")[:500])

# 3. Check environment variables
print("\n=== 环境变量 ===")
print(run("env | grep -iE 'rain|yun|cloud|nat' 2>/dev/null || echo none")[:200])

# 4. Check what's in /etc/network or netplan
print("\n=== 网络配置 ===")
print(run("cat /etc/netplan/*.yaml 2>/dev/null | head -30")[:500])
print(run("cat /etc/network/interfaces 2>/dev/null || echo no interfaces file")[:200])

# 5. Check if there's a web-based management page embedded
print("\n=== 检查默认网关 ===")
out = run("curl -s --connect-timeout 5 http://172.16.0.1/ 2>/dev/null | head -20 || echo 'gateway no response'")
print(out[:300])

# 6. Try with different URL patterns that RainYun uses
print("\n=== 尝试 RainYun 访问域名 ===")
out = run("curl -s --connect-timeout 5 http://183.66.27.22:10080/ 2>/dev/null | head -5")
print(f"  Nginx 响应正常: {out[:200]}")

# 7. Install and try Python HTTP server on alternative ports
print("\n=== 尝试 Python HTTP server 备用端口测试 ===")
import socket
# Check common alternative ports
for port in [8080, 8888, 3000, 5000]:
    s = socket.socket()
    result = s.connect_ex(('183.66.27.22', port))
    if result == 0:
        print(f"  端口 {port}: 开放")
    s.close()

ssh.close()

# 8. Also try from our local machine
print("\n=== 从本机尝试连接 ===")
import socket
test_ports = [80, 10080, 8080, 443, 8443, 31974]
for port in test_ports:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(3)
    result = s.connect_ex(('183.66.27.22', port))
    status = "开放" if result == 0 else "关闭"
    if port == 31974:
        print(f"  183.66.27.22:{port} → {status} (SSH端口)")
    elif status == "开放":
        print(f"  183.66.27.22:{port} → {status}")
    s.close()
