.PHONY: build up down logs shell backup restore users projects stats help

# 默认目标
help:
	@echo "Overleaf Admin Tool - 可用命令:"
	@echo ""
	@echo "  make build          - 构建 Docker 镜像"
	@echo "  make up             - 启动服务"
	@echo "  make down           - 停止服务"
	@echo "  make logs           - 查看日志"
	@echo "  make shell          - 进入容器 Shell"
	@echo ""
	@echo "管理命令 (需要先启动服务):"
	@echo "  make backup         - 备份数据库"
	@echo "  make restore FILE=<file> - 恢复数据库"
	@echo "  make users          - 列出用户"
	@echo "  make projects       - 列出项目"
	@echo "  make stats          - 显示统计信息"
	@echo ""
	@echo "Python 工具:"
	@echo "  make py-users       - 使用 Python 工具列出用户"
	@echo "  make py-projects    - 使用 Python 工具列出项目"
	@echo "  make py-stats       - 使用 Python 工具显示统计"
	@echo ""

# 构建镜像
build:
	docker-compose build

# 启动服务
up:
	docker-compose up -d
	@echo "服务已启动，使用 'make logs' 查看日志"

# 停止服务
down:
	docker-compose down

# 查看日志
logs:
	docker-compose logs -f

# 进入容器
shell:
	docker exec -it overleaf-admin /bin/bash

# 备份数据库
backup:
	docker exec overleaf-admin ./admin.sh backup

# 恢复数据库
restore:
	@if [ -z "$(FILE)" ]; then \
		echo "错误: 请指定备份文件, 例如: make restore FILE=/backups/xxx.tar.gz"; \
		exit 1; \
	fi
	docker exec overleaf-admin ./admin.sh restore $(FILE)

# 列出用户
users:
	docker exec overleaf-admin ./admin.sh list-users

# 列出项目
projects:
	docker exec overleaf-admin ./admin.sh list-projects

# 显示统计
stats:
	docker exec overleaf-admin ./admin.sh stats

# Python 工具命令
py-users:
	docker exec overleaf-admin python3 overleaf_admin.py users list

py-projects:
	docker exec overleaf-admin python3 overleaf_admin.py projects list

py-stats:
	docker exec overleaf-admin python3 overleaf_admin.py system stats

py-large-projects:
	docker exec overleaf-admin python3 overleaf_admin.py projects large

# 清理
clean:
	docker-compose down -v
	@echo "服务已停止并清理卷"
