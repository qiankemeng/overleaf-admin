FROM python:3.11-slim

# 安装基础工具和 Docker CLI
RUN apt-get update && apt-get install -y \
    curl \
    openssl \
    ca-certificates \
    gnupg \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
    && chmod a+r /etc/apt/keyrings/docker.asc \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian bookworm stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null \
    && apt-get update \
    && apt-get install -y docker-ce-cli \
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
