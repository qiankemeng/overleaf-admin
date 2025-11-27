FROM python:3.11-slim

# 安装 MongoDB 工具
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    curl \
    && wget -qO - https://www.mongodb.org/static/pgp/server-7.0.asc | apt-key add - \
    && echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/debian bullseye/mongodb-org/7.0 main" | tee /etc/apt/sources.list.d/mongodb-org-7.0.list \
    && apt-get update \
    && apt-get install -y mongodb-org-tools mongodb-org-shell \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用文件
COPY admin.sh .
COPY overleaf_admin.py .

# 设置脚本权限
RUN chmod +x admin.sh overleaf_admin.py

# 创建备份目录
RUN mkdir -p /backups

# 设置环境变量
ENV PYTHONUNBUFFERED=1

# 默认命令
CMD ["./admin.sh", "help"]
