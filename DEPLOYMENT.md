# Overleaf CE Admin Tool - 部署指南

## 推送到 GitHub

Git 仓库已经初始化并配置好远程仓库。要推送代码到 GitHub，请执行：

```bash
cd /opt/overleaf-admin
git push -u origin main
```

如果推送失败，您可能需要配置 GitHub 身份验证：

### 方法 1: 使用 Personal Access Token (推荐)

1. 在 GitHub 创建 Personal Access Token:
   - 访问 https://github.com/settings/tokens
   - 点击 "Generate new token (classic)"
   - 选择 `repo` 权限
   - 生成并复制 token

2. 使用 token 推送:
```bash
git push https://YOUR_TOKEN@github.com/qiankemeng/overleaf-admin.git main
```

### 方法 2: 使用 SSH

1. 生成 SSH 密钥（如果还没有）:
```bash
ssh-keygen -t ed25519 -C "2770998795@qq.com"
```

2. 添加 SSH 密钥到 GitHub:
   - 复制 `~/.ssh/id_ed25519.pub` 的内容
   - 访问 https://github.com/settings/keys
   - 添加新的 SSH 密钥

3. 修改远程仓库 URL:
```bash
git remote set-url origin git@github.com:qiankemeng/overleaf-admin.git
git push -u origin main
```

## 部署到服务器

### 前置条件

1. 已安装 Docker 和 Docker Compose
2. 已运行 Overleaf CE 实例

### 快速开始

1. 克隆仓库:
```bash
git clone https://github.com/qiankemeng/overleaf-admin.git
cd overleaf-admin
```

2. 配置环境变量:
```bash
cp .env.example .env
nano .env
```

编辑 `.env` 文件，配置以下参数：
```env
MONGO_HOST=mongodb          # MongoDB 主机名（通常是 docker-compose 中的服务名）
MONGO_PORT=27017
MONGO_DB=sharelatex
MONGO_USER=root             # 如果 MongoDB 启用了认证
MONGO_PASSWORD=your_password
BACKUP_DIR=/backups
BACKUP_RETENTION_DAYS=30
```

3. 修改 docker-compose.yml（如果需要）:

   如果您的 Overleaf 使用的 Docker 网络不是 `overleaf_default`，请修改 `docker-compose.yml` 中的网络配置：

```yaml
networks:
  overleaf_network:
    external: true
    name: your_actual_network_name  # 修改为实际的网络名称
```

   查找 Overleaf 的网络名称：
```bash
docker network ls
```

4. 构建并启动服务:
```bash
make build
make up
```

或者使用 docker-compose:
```bash
docker-compose build
docker-compose up -d
```

### 验证部署

检查容器是否正常运行：
```bash
docker ps | grep overleaf-admin
```

查看日志：
```bash
make logs
# 或
docker logs overleaf-admin
```

## 使用示例

### 使用 Makefile（推荐）

```bash
# 备份数据库
make backup

# 列出用户
make users

# 列出项目
make projects

# 显示统计信息
make stats

# 使用 Python 工具
make py-users
make py-projects
make py-stats
```

### 直接使用 Docker

```bash
# Shell 脚本方式
docker exec overleaf-admin ./admin.sh backup
docker exec overleaf-admin ./admin.sh list-users
docker exec overleaf-admin ./admin.sh create-admin newadmin@example.com

# Python 脚本方式
docker exec overleaf-admin python3 overleaf_admin.py users list
docker exec overleaf-admin python3 overleaf_admin.py users create admin@example.com --password yourpassword --admin
docker exec overleaf-admin python3 overleaf_admin.py projects large --size 100
docker exec overleaf-admin python3 overleaf_admin.py system stats
```

### 进入容器交互式操作

```bash
make shell
# 或
docker exec -it overleaf-admin /bin/bash
```

## 常见问题

### 1. 无法连接到 MongoDB

检查以下几点：
- MongoDB 容器是否正在运行
- 网络配置是否正确
- 认证信息是否正确

```bash
# 查看 Overleaf 的 MongoDB 容器
docker ps | grep mongo

# 测试网络连接
docker exec overleaf-admin ping mongodb
```

### 2. 备份失败

确保备份目录有写入权限：
```bash
chmod 755 ./backups
```

### 3. 找不到 Docker 网络

查找 Overleaf 使用的网络：
```bash
docker network ls
docker inspect <overleaf_container_name> | grep NetworkMode
```

## 安全建议

1. **保护 .env 文件**: 确保 `.env` 文件不会被提交到版本控制
2. **定期备份**: 使用 cron 定时任务自动备份
3. **限制访问**: 只允许授权用户访问管理工具容器
4. **使用强密码**: MongoDB 认证使用强密码
5. **监控日志**: 定期检查操作日志

## 自动化备份

创建 cron 任务自动备份：

```bash
# 编辑 crontab
crontab -e

# 每天凌晨 2 点备份
0 2 * * * cd /opt/overleaf-admin && make backup >> /var/log/overleaf-backup.log 2>&1
```

## 更新项目

```bash
cd /opt/overleaf-admin
git pull origin main
make down
make build
make up
```

## 故障排除

### 查看容器日志
```bash
docker logs overleaf-admin
docker logs overleaf-admin --tail 100 -f
```

### 重启服务
```bash
make down
make up
```

### 完全重建
```bash
make clean
make build
make up
```

## 卸载

```bash
cd /opt/overleaf-admin
make down
docker rmi overleaf-admin_overleaf-admin
cd ..
rm -rf overleaf-admin
```

## 获取帮助

- 查看可用命令: `make help`
- Shell 脚本帮助: `docker exec overleaf-admin ./admin.sh help`
- Python 工具帮助: `docker exec overleaf-admin python3 overleaf_admin.py --help`
- GitHub Issues: https://github.com/qiankemeng/overleaf-admin/issues
