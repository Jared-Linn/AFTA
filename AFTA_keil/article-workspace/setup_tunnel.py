#!/usr/bin/env python3
"""Set up Cloudflare Tunnel to bypass NAT issue."""
import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('183.66.27.22', port=31974, username='root', password='8yAmQYcS8wnLLXuv',
            timeout=15, look_for_keys=False, allow_agent=False)

def run(cmd, timeout=30):
    s, o, e = ssh.exec_command(cmd, timeout=timeout)
    ec = o.channel.recv_exit_status()
    out = o.read().decode('utf-8','replace')
    err = e.read().decode('utf-8','replace')
    return out, err, ec

print("=" * 60)
print("方案 A: 通过 Cloudflare Tunnel 公网访问")
print("=" * 60)

# Check architecture
print("\n[1] 检查系统架构...")
out, _, _ = run("uname -m")
arch = out.strip()
print(f"  架构: {arch}")

# Define download URL based on architecture
if arch == "x86_64" or arch == "amd64":
    url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"
elif arch == "aarch64" or arch == "arm64":
    url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64"
else:
    url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-{arch}"

# Check if cloudflared already installed
print("\n[2] 检查 cloudflared...")
out, _, _ = run("which cloudflared 2>/dev/null || echo not_installed")
if out.strip() == "not_installed":
    print("  下载 cloudflared...")
    out, err, ec = run(f"curl -sL {url} -o /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared", timeout=60)
    if ec == 0:
        out, _, _ = run("cloudflared --version")
        print(f"  安装成功: {out.strip()}")
    else:
        print(f"  下载失败，尝试通过 apt 安装...")
        # Try via package manager
        out, _, ec2 = run("apt-get install -y -qq cloudflared 2>/dev/null || echo fail", timeout=60)
        if "fail" in out:
            print("  apt 安装也失败了")
            # Manual download from GitHub
            run("curl -sL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o /tmp/cloudflared.deb", timeout=60)
            out, _, ec3 = run("dpkg -i /tmp/cloudflared.deb 2>/dev/null || echo dpkg_fail")
            if "dpkg_fail" in out:
                print("  ❌ 所有安装方式都失败了")
else:
    out, _, _ = run("cloudflared --version")
    print(f"  已安装: {out.strip()}")

# Verify installation
out, _, _ = run("which cloudflared 2>/dev/null || echo fail")
if "fail" in out:
    print("\n❌ cloudflared 安装失败，尝试备用方案...")
else:
    print("✅ cloudflared 安装成功")

    # Create tunnel config
    print("\n[3] 创建隧道配置...")
    # First check if already logged in
    out, _, _ = run("cloudflared tunnel list 2>/dev/null || echo not_configured")
    if "not_configured" in out:
        print("""
⚠️  需要 Cloudflare 登录认证才能创建隧道。

请按以下步骤操作：

【方法 1】使用 Cloudflare Tunnel（推荐）
  1. 在浏览器中运行:
     ! cloudflared tunnel login

  2. 创建隧道:
     ! cloudflared tunnel create showcase

  3. 配置 DNS:
     ! cloudflared tunnel route dns showcase 你的域名

  4. 创建配置文件 /root/.cloudflared/config.yml:
     tunnel: showcase
     credentials-file: /root/.cloudflared/<tunnel-id>.json
     ingress:
       - hostname: 你的域名
         service: http://localhost:80
       - service: http_status:404

  5. 安装为服务:
     ! cloudflared service install

  6. 启动:
     ! systemctl start cloudflared

【方法 2】使用 TryCloudflare（临时隧道，无需账号）
    运行:
    ! cloudflared tunnel --url http://localhost:80

    会生成一个 https://xxxx.trycloudflare.com 地址，5分钟有效

【方法 3】使用雨云控制台（永久方案）
    访问 https://console.rainyun.com
    找到 NAT 端口映射设置，添加一条规则:
      外部端口: 10080
      内部端口: 80
      协议: TCP
""")
    else:
        print(out[:500])

ssh.close()
