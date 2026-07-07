#!/usr/bin/env python3
"""
雨云服务器项目展示网站部署脚本
===============================
自动完成：SSH连接 → 系统初始化 → Nginx安装配置 → 页面部署
"""

import paramiko
import os
import time
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
SSH_HOST = "183.66.27.22"
SSH_PORT = 31974
SSH_USER = "root"
SSH_PASS = "8yAmQYcS8wnLLXuv"
NGINX_PORT = 10080

# 本地文件路径
BASE_DIR = Path(__file__).parent
DIST_HTML = BASE_DIR / "dist" / "index.html"

# 远程路径
REMOTE_WEB_ROOT = "/var/www/showcase"
REMOTE_PROJECTS = f"{REMOTE_WEB_ROOT}/projects"
REMOTE_CSS = f"{REMOTE_WEB_ROOT}/css"
REMOTE_NGINX_AVAILABLE = "/etc/nginx/sites-available/showcase"
REMOTE_NGINX_ENABLED = "/etc/nginx/sites-enabled/showcase"


def run_ssh(ssh, command, sudo=False, timeout=30):
    """Run a command via SSH and return stdout + stderr."""
    if sudo:
        command = f"sudo {command}"
    print(f"  $ {command}")
    stdin, stdout, stderr = ssh.exec_command(command, timeout=timeout)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out:
        print(f"    stdout: {out[:500]}")
    if err and exit_code != 0:
        print(f"    stderr: {err[:500]}")
    return exit_code, out, err


def main():
    print("=" * 60)
    print("雨云服务器项目展示网站部署")
    print("=" * 60)

    # ── Step 0: 检查本地文件 ──
    if not DIST_HTML.exists():
        print(f"\n[错误] 找不到构建产物: {DIST_HTML}")
        print("请先运行 npm run build 生成 dist/index.html")
        return 1
    dist_size = DIST_HTML.stat().st_size
    print(f"\n[✓] 本地构建产物: {DIST_HTML} ({dist_size/1024:.0f} KB)")

    # ── Step 1: SSH 连接 ──
    print(f"\n[1/5] 连接服务器 {SSH_HOST}:{SSH_PORT} ...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(SSH_HOST, port=SSH_PORT, username=SSH_USER, password=SSH_PASS, timeout=15)
        print("[✓] SSH 连接成功")
    except Exception as e:
        print(f"[✗] SSH 连接失败: {e}")
        return 1

    try:
        # ── Step 2: 系统初始化 ──
        print(f"\n[2/5] 系统初始化（更新 apt 并安装 Nginx）...")

        # 检测 OS
        code, out, _ = run_ssh(ssh, "cat /etc/os-release | grep -E '^ID=' | head -1")
        os_id = out.replace("ID=", "").strip().strip('"')
        print(f"    操作系统: {os_id}")

        # 更新包列表
        print("  更新 apt 缓存...")
        run_ssh(ssh, "apt-get update -qq", sudo=True, timeout=120)

        # 安装 Nginx
        print("  安装 Nginx...")
        code, out, err = run_ssh(ssh, "apt-get install -y -qq nginx", sudo=True, timeout=120)
        if code != 0:
            print(f"  Nginx 安装失败: {err}")
            return 1
        print("  [✓] Nginx 安装完成")

        # 验证 Nginx
        run_ssh(ssh, "nginx -v")

        # ── Step 3: 创建目录结构 ──
        print(f"\n[3/5] 创建站点目录结构...")
        for d in [REMOTE_WEB_ROOT, REMOTE_PROJECTS, REMOTE_CSS]:
            run_ssh(ssh, f"mkdir -p {d}")

        # ── Step 4: 配置 Nginx ──
        print(f"\n[4/5] 配置 Nginx...")

        nginx_conf = f"""server {{
    listen {NGINX_PORT};
    listen [::]:{NGINX_PORT};

    root {REMOTE_WEB_ROOT};
    index index.html;

    # Gzip 压缩（reacticle 产物约 2MB）
    gzip on;
    gzip_types text/html text/css text/javascript application/javascript application/json;
    gzip_min_length 1000;
    gzip_comp_level 5;

    # 日志
    access_log /var/log/nginx/showcase_access.log;
    error_log /var/log/nginx/showcase_error.log;

    # 主站页面
    location / {{
        try_files $uri $uri/ /index.html;
    }}

    # 项目文件缓存
    location /projects/ {{
        try_files $uri $uri/ /index.html;
        expires 1d;
        add_header Cache-Control "public, no-transform";
    }}

    # 静态资源
    location /css/ {{
        expires 7d;
        add_header Cache-Control "public, immutable";
    }}
}}
"""
        # 上传 Nginx 配置
        with ssh.open_sftp() as sftp:
            with sftp.open(REMOTE_NGINX_AVAILABLE, "w") as f:
                f.write(nginx_conf)
        print(f"  [✓] Nginx 配置已写入 {REMOTE_NGINX_AVAILABLE}")

        # 启用站点
        run_ssh(ssh, f"ln -sf {REMOTE_NGINX_AVAILABLE} {REMOTE_NGINX_ENABLED}")

        # 删除默认站点
        run_ssh(ssh, "rm -f /etc/nginx/sites-enabled/default")

        # 测试配置
        code, out, err = run_ssh(ssh, "nginx -t")
        if code != 0:
            print(f"  [✗] Nginx 配置测试失败: {err}")
            # 尝试修正
            run_ssh(ssh, "nginx -t 2>&1", sudo=True)
            return 1
        print("  [✓] Nginx 配置测试通过")

        # ── Step 5: 创建展示站主页面 ──
        print(f"\n[5/5] 创建展示站主页面...")

        # index.html
        index_html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>项目展示 | Project Showcase</title>
    <link rel="stylesheet" href="/css/style.css">
</head>
<body>
    <header class="hero">
        <div class="hero-content">
            <h1>项目展示</h1>
            <p class="subtitle">嵌入式开发 · 单片机 · 个人作品</p>
        </div>
    </header>

    <main class="container">
        <section class="projects-grid">
            <!-- STM32 UART 串口通信实验 -->
            <a href="/projects/stm32-uart/" class="project-card">
                <div class="card-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                        <rect x="3" y="3" width="18" height="18" rx="2"/>
                        <circle cx="8" cy="8" r="1.5"/>
                        <circle cx="16" cy="8" r="1.5"/>
                        <circle cx="8" cy="16" r="1.5"/>
                        <circle cx="16" cy="16" r="1.5"/>
                        <line x1="8" y1="8" x2="16" y2="16"/>
                        <line x1="16" y1="8" x2="8" y2="16"/>
                    </svg>
                </div>
                <h2>STM32 串口通信实验</h2>
                <p class="card-desc">基于 STM32F103 的 USART 串口通信实验，包含完整代码分析和波形讲解。</p>
                <div class="card-tags">
                    <span class="tag">STM32</span>
                    <span class="tag">UART</span>
                    <span class="tag">嵌入式</span>
                </div>
            </a>

            <!-- 占位卡片：后续项目可在此追加 -->
            <div class="project-card placeholder">
                <div class="card-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                        <line x1="12" y1="5" x2="12" y2="19"/>
                        <line x1="5" y1="12" x2="19" y2="12"/>
                    </svg>
                </div>
                <h2>更多项目即将上线</h2>
                <p class="card-desc">新项目正在开发中，敬请期待 ...</p>
            </div>
        </section>
    </main>

    <footer class="footer">
        <p>&copy; 2026 Project Showcase</p>
    </footer>
</body>
</html>"""

        # style.css
        style_css = """/* ── 全局 ── */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans SC", sans-serif;
    background: #0f0f11;
    color: #e8e8ed;
    min-height: 100vh;
    line-height: 1.6;
}

a {
    text-decoration: none;
    color: inherit;
}

/* ── Hero 头部 ── */
.hero {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 60px 20px;
    text-align: center;
    position: relative;
    overflow: hidden;
}

.hero::after {
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 30% 50%, rgba(79, 172, 254, 0.08) 0%, transparent 60%);
    pointer-events: none;
}

.hero-content {
    position: relative;
    z-index: 1;
}

.hero h1 {
    font-size: 2.8rem;
    font-weight: 700;
    background: linear-gradient(135deg, #e8e8ed, #4facfe);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 10px;
}

.subtitle {
    font-size: 1.1rem;
    color: #8888aa;
    letter-spacing: 2px;
}

/* ── 容器 ── */
.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 40px 20px;
}

/* ── 项目网格 ── */
.projects-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 24px;
}

/* ── 项目卡片 ── */
.project-card {
    background: #1c1c22;
    border: 1px solid #2a2a32;
    border-radius: 16px;
    padding: 32px 24px;
    transition: all 0.3s ease;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
}

.project-card:hover {
    border-color: #4facfe;
    transform: translateY(-4px);
    box-shadow: 0 12px 40px rgba(79, 172, 254, 0.15);
    background: #22222a;
}

.project-card.placeholder {
    opacity: 0.5;
    cursor: default;
    border-style: dashed;
}

.project-card.placeholder:hover {
    transform: none;
    box-shadow: none;
    border-color: #2a2a32;
    background: #1c1c22;
}

.card-icon {
    width: 48px;
    height: 48px;
    padding: 10px;
    background: rgba(79, 172, 254, 0.1);
    border-radius: 12px;
    margin-bottom: 16px;
    color: #4facfe;
}

.project-card h2 {
    font-size: 1.2rem;
    font-weight: 600;
    margin-bottom: 10px;
    color: #f0f0f5;
}

.card-desc {
    font-size: 0.9rem;
    color: #9e9eb0;
    line-height: 1.6;
    flex: 1;
    margin-bottom: 16px;
}

.card-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.tag {
    display: inline-block;
    padding: 4px 12px;
    background: rgba(79, 172, 254, 0.1);
    color: #4facfe;
    border: 1px solid rgba(79, 172, 254, 0.2);
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 500;
}

/* ── 页脚 ── */
.footer {
    text-align: center;
    padding: 40px 20px;
    color: #555;
    font-size: 0.9rem;
}

/* ── 响应式 ── */
@media (max-width: 640px) {
    .hero h1 { font-size: 2rem; }
    .projects-grid { grid-template-columns: 1fr; }
    .hero { padding: 40px 16px; }
    .container { padding: 24px 16px; }
}
"""

        # 上传静态文件
        with ssh.open_sftp() as sftp:
            with sftp.open(f"{REMOTE_WEB_ROOT}/index.html", "w") as f:
                f.write(index_html)
            with sftp.open(f"{REMOTE_CSS}/style.css", "w") as f:
                f.write(style_css)
        print("  [✓] 主页面 index.html + style.css 已上传")

        # 上传项目文件（STM32 UART article）
        print(f"\n  上传项目：STM32 UART 串口通信实验...")
        project_dir = f"{REMOTE_PROJECTS}/stm32-uart"
        run_ssh(ssh, f"mkdir -p {project_dir}")

        with ssh.open_sftp() as sftp:
            remote_path = f"{project_dir}/index.html"
            sftp.put(str(DIST_HTML), remote_path)
            # 检查文件大小
            stat = sftp.stat(remote_path)
            print(f"  [✓] 已上传 stm32-uart/index.html ({stat.st_size / 1024:.0f} KB)")

        # ── Step 6: 重启 Nginx ──
        print(f"\n  重启 Nginx...")
        run_ssh(ssh, "systemctl restart nginx", sudo=True)
        run_ssh(ssh, "systemctl enable nginx", sudo=True)
        print("  [✓] Nginx 已重启并设置为开机自启")

        # ── Step 7: 验证 ──
        print(f"\n{'=' * 60}")
        print("验证")
        print(f"{'=' * 60}")

        # 本地验证
        code, out, _ = run_ssh(ssh, f"curl -s -o /dev/null -w '%{{http_code}}' http://localhost:{NGINX_PORT}")
        print(f"  Nginx 响应状态码: {out}")

        code2, out2, _ = run_ssh(ssh,
            f"curl -s -o /dev/null -w '%{{http_code}}' http://localhost:{NGINX_PORT}/projects/stm32-uart/")
        print(f"  项目页面响应状态码: {out2}")

        # 防火墙检查
        code3, out3, _ = run_ssh(ssh, "ufw status 2>/dev/null || echo 'ufw not active'")
        print(f"  防火墙状态: {out3[:100] if out3 else '未启用'}")

        print(f"\n{'=' * 60}")
        print("部署完成！")
        print(f"{'=' * 60}")
        print(f"\n  公网访问: http://183.66.27.22")
        print(f"  SSH 端口: {SSH_PORT}")
        print(f"  内部端口: {NGINX_PORT} (NAT 80 -> {NGINX_PORT})")
        print(f"\n  添加新项目：")
        print(f"    1. 在 /var/www/showcase/projects/ 下新建目录")
        print(f"    2. 放入 index.html")
        print(f"    3. 更新 /var/www/showcase/index.html 添加卡片")
        print()

    except Exception as e:
        print(f"\n[✗] 出错: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        ssh.close()

    return 0


if __name__ == "__main__":
    exit(main())
