# 快速启动指南

## 当前环境信息

✅ **已检测到的 Overleaf 环境：**
- MongoDB 容器: `mongo` (MongoDB 8.0)
- Overleaf 容器: `sharelatex`
- Redis 容器: `redis`
- Docker 网络: `overleaf_default`
- 数据库: `sharelatex` (无认证)
- 用户数: 5
- 项目数: 4

## 构建和启动

### 1. 构建 Docker 镜像

```bash
cd /opt/overleaf-admin
docker compose build
```

### 2. 启动服务

```bash
docker compose up -d
```

### 3. 检查容器状态

```bash
docker ps | grep overleaf-admin
docker logs overleaf-admin
```

## 测试管理工具

### 测试 1: 列出所有用户

```bash
# 使用 Python 工具
docker exec overleaf-admin python3 overleaf_admin.py users list

# 使用 Shell 脚本
docker exec overleaf-admin ./admin.sh list-users
```

### 测试 2: 显示系统统计

```bash
# Python 工具
docker exec overleaf-admin python3 overleaf_admin.py system stats

# Shell 脚本
docker exec overleaf-admin ./admin.sh stats
```

### 测试 3: 列出项目

```bash
# Python 工具
docker exec overleaf-admin python3 overleaf_admin.py projects list

# Shell 脚本
docker exec overleaf-admin ./admin.sh list-projects
```

### 测试 4: 创建管理员用户

```bash
# Python 工具（推荐）
docker exec overleaf-admin python3 overleaf_admin.py users create \
  admin@example.com --password Admin123! --admin

# Shell 脚本（会调用 Python 工具）
docker exec overleaf-admin ./admin.sh create-admin admin@example.com yourpassword
```

### 测试 5: 备份数据库

```bash
docker exec overleaf-admin ./admin.sh backup

# 查看备份文件
ls -lh backups/
```

## 使用 Makefile 简化操作

```bash
# 查看所有可用命令
make help

# 快速命令
make users          # 列出用户
make projects       # 列出项目
make stats          # 显示统计
make backup         # 备份数据库
make py-users       # 使用 Python 工具列出用户
```

## 进入容器交互式操作

```bash
# 方法 1: 使用 Makefile
make shell

# 方法 2: 直接使用 docker
docker exec -it overleaf-admin /bin/bash

# 进入容器后可以直接运行命令
./admin.sh help
python3 overleaf_admin.py --help
```

## 常用管理操作

### 用户管理

```bash
# 列出所有用户
docker exec overleaf-admin python3 overleaf_admin.py users list

# 仅列出管理员
docker exec overleaf-admin python3 overleaf_admin.py users list --admin-only

# 创建普通用户
docker exec overleaf-admin python3 overleaf_admin.py users create \
  user@example.com --password UserPass123

# 创建管理员
docker exec overleaf-admin python3 overleaf_admin.py users create \
  admin@example.com --password AdminPass123 --admin

# 设置用户为管理员
docker exec overleaf-admin python3 overleaf_admin.py users set-admin \
  user@example.com --enable

# 取消管理员权限
docker exec overleaf-admin python3 overleaf_admin.py users set-admin \
  user@example.com --disable

# 重置密码
docker exec overleaf-admin python3 overleaf_admin.py users reset-password \
  user@example.com --password NewPass123
```

### 项目管理

```bash
# 列出所有项目
docker exec overleaf-admin python3 overleaf_admin.py projects list

# 列出特定用户的项目
docker exec overleaf-admin python3 overleaf_admin.py projects list \
  --owner user@example.com

# 查找大型项目（大于 100MB）
docker exec overleaf-admin python3 overleaf_admin.py projects large --size 100

# 限制结果数量
docker exec overleaf-admin python3 overleaf_admin.py projects list --limit 10
```

### 数据库备份与恢复

```bash
# 创建备份
docker exec overleaf-admin ./admin.sh backup

# 列出所有备份
docker exec overleaf-admin ./admin.sh list-backups

# 恢复备份（需要确认）
docker exec -it overleaf-admin ./admin.sh restore /backups/overleaf_backup_20231127_120000.tar.gz
```

### 系统维护

```bash
# 显示系统统计
docker exec overleaf-admin python3 overleaf_admin.py system stats

# 清理过期数据（30天前的已删除项目）
docker exec overleaf-admin python3 overleaf_admin.py system cleanup

# 自定义清理天数
docker exec overleaf-admin python3 overleaf_admin.py system cleanup --days 60

# 优化数据库索引
docker exec overleaf-admin ./admin.sh optimize
```

## 故障排除

### 问题 1: 无法连接到 MongoDB

```bash
# 检查网络连接
docker exec overleaf-admin ping -c 3 mongo

# 检查 MongoDB 容器状态
docker ps | grep mongo

# 查看管理工具日志
docker logs overleaf-admin
```

### 问题 2: Python 脚本执行失败

```bash
# 进入容器检查
docker exec -it overleaf-admin /bin/bash

# 测试 Python 环境
python3 --version
python3 -c "import pymongo; print(pymongo.__version__)"

# 测试 MongoDB 连接
python3 overleaf_admin.py system stats
```

### 问题 3: 权限问题

```bash
# 检查文件权限
docker exec overleaf-admin ls -la /app

# 检查备份目录权限
docker exec overleaf-admin ls -la /backups
```

## 停止和清理

```bash
# 停止服务
docker compose down

# 停止并删除卷
docker compose down -v

# 重建服务
docker compose down
docker compose build --no-cache
docker compose up -d
```

## 自动化备份

可以在宿主机上创建 cron 任务：

```bash
# 编辑 crontab
crontab -e

# 每天凌晨 2 点备份
0 2 * * * cd /opt/overleaf-admin && docker exec overleaf-admin ./admin.sh backup >> /var/log/overleaf-backup.log 2>&1
```

## 推送到 GitHub

```bash
cd /opt/overleaf-admin

# 提交更改
git add -A
git commit -m "Update admin tool configuration"

# 推送到 GitHub
git push origin main
```

如果需要身份验证，使用 Personal Access Token 或 SSH 密钥（详见 DEPLOYMENT.md）。
