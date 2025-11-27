# Overleaf CE Web 管理界面

## 🌐 访问地址

Web 管理界面运行在 **8801 端口**：

```
http://your-server-ip:8801
或
http://localhost:8801
```

## ✨ 功能特性

### 📊 仪表盘
- 实时系统统计
- 用户和项目概览
- 数据库大小监控
- 快捷操作按钮

### 👥 用户管理
- 列出所有用户
- 创建新用户（支持管理员/普通用户）
- 切换管理员权限
- 重置用户密码
- 筛选仅显示管理员

### 📁 项目管理
- 列出所有项目
- 查看项目所有者
- 显示最后更新时间

### 💾 备份管理
- 一键创建数据库备份
- 查看所有备份文件
- 下载备份到本地
- 显示备份大小和创建时间

### 🔧 系统维护
- 优化数据库索引
- 清理过期数据（可自定义天数）
- 系统健康状态监控

## 🚀 快速开始

### 1. 重新构建和启动

```bash
cd /opt/overleaf-admin

# 停止现有容器
docker compose down

# 重新构建（包含 Web 界面）
docker compose build

# 启动服务
docker compose up -d
```

### 2. 检查服务状态

```bash
# 查看容器日志
docker logs overleaf-admin

# 检查端口是否开放
netstat -tulpn | grep 8801

# 或使用 docker
docker ps | grep overleaf-admin
```

### 3. 访问界面

打开浏览器访问：
- 本地: `http://localhost:8801`
- 远程: `http://your-server-ip:8801`

## 📱 界面截图说明

### 仪表盘
- 4个统计卡片显示关键指标
- 系统信息表格
- 快捷操作按钮

### 用户管理
- 表格显示所有用户信息
- 每个用户有操作按钮：
  - 🛡️ 切换管理员权限
  - 🔑 重置密码
- 顶部有"创建用户"按钮

### 备份管理
- 显示所有备份文件列表
- 每个备份有下载按钮
- 顶部有"创建备份"按钮

## 🔐 安全建议

### 1. 防火墙配置

如果服务器暴露在公网，建议配置防火墙：

```bash
# 仅允许特定 IP 访问 8801
sudo ufw allow from YOUR_IP to any port 8801
```

### 2. 反向代理 + HTTPS

推荐使用 Nginx 反向代理并配置 HTTPS：

```nginx
server {
    listen 443 ssl http2;
    server_name admin.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8801;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 3. 添加认证

考虑使用 Nginx 基本认证：

```bash
# 安装工具
sudo apt-get install apache2-utils

# 创建密码文件
sudo htpasswd -c /etc/nginx/.htpasswd admin

# 在 Nginx 配置中添加
auth_basic "Restricted Access";
auth_basic_user_file /etc/nginx/.htpasswd;
```

## 🐛 故障排除

### 问题 1: 端口被占用

```bash
# 检查端口占用
sudo lsof -i :8801

# 修改端口（在 docker-compose.yml 中）
ports:
  - "8802:8801"  # 改为 8802
```

### 问题 2: 无法访问 Web 界面

```bash
# 检查容器日志
docker logs overleaf-admin

# 检查容器是否运行
docker ps | grep overleaf-admin

# 测试端口连接
curl http://localhost:8801/health
```

### 问题 3: API 调用失败

```bash
# 检查 MongoDB 连接
docker exec overleaf-admin python3 -c "from overleaf_admin import OverleafAdmin; admin = OverleafAdmin()"

# 查看详细日志
docker logs overleaf-admin -f
```

### 问题 4: 备份功能不工作

```bash
# 检查备份目录权限
ls -la backups/

# 手动测试备份
docker exec overleaf-admin ./admin.sh backup

# 检查 Docker socket 权限
docker exec overleaf-admin docker ps
```

## 📋 API 端点

Web 界面使用以下 REST API：

### 统计信息
- `GET /api/stats` - 获取系统统计

### 用户管理
- `GET /api/users` - 列出用户
- `POST /api/users` - 创建用户
- `PUT /api/users/<email>/admin` - 更新管理员状态
- `PUT /api/users/<email>/password` - 重置密码

### 项目管理
- `GET /api/projects` - 列出项目

### 备份管理
- `GET /api/backups` - 列出备份
- `POST /api/backup` - 创建备份
- `GET /api/backups/<filename>` - 下载备份

### 系统维护
- `POST /api/optimize` - 优化数据库
- `POST /api/cleanup` - 清理数据

### 健康检查
- `GET /health` - 服务健康状态

## 🎨 自定义

### 修改端口

编辑 `docker-compose.yml`:
```yaml
ports:
  - "YOUR_PORT:8801"
```

### 修改样式

编辑 `templates/index.html` 中的 CSS 部分，或创建自定义 CSS 文件。

### 添加功能

1. 在 `web_admin.py` 中添加 API 端点
2. 在 `templates/index.html` 中添加 UI
3. 在 `static/js/admin.js` 中添加前端逻辑

## 📞 技术支持

- GitHub Issues: https://github.com/qiankemeng/overleaf-admin/issues
- 查看日志: `docker logs overleaf-admin`
- 健康检查: `http://localhost:8801/health`
