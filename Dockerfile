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
# 尝试多个镜像源以确保成功
RUN pip install --no-cache-dir -r requirements.txt || \
    pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt || \
    pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt

# 复制应用文件
COPY admin.sh .
COPY overleaf_admin.py .
COPY web_admin.py .
COPY templates ./templates
COPY static ./static

# 设置脚本权限
RUN chmod +x admin.sh overleaf_admin.py web_admin.py

# 创建备份目录
RUN mkdir -p /backups

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=web_admin.py

# 暴露端口
EXPOSE 8801

# 默认命令 - 启动 Web 服务
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8801", "web_admin:app"]
