FROM python:3.9-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用文件
COPY udp_server.py .
COPY config.ini .

# 创建日志目录
RUN mkdir -p /app/logs

# 暴露UDP端口
EXPOSE 9999/udp

# 运行服务器
CMD ["python", "udp_server.py"]