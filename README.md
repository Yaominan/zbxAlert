# UDP告警推送服务

这是一个UDP服务器，用于接收告警消息并将其推送到企业微信。适用于Zabbix、Prometheus等监控系统的告警推送。

## 功能特点

- 轻量级UDP服务器，低资源占用
- 支持JSON格式的告警消息解析
- 集成企业微信应用消息推送
- 支持企业微信群机器人webhook推送（适合普通用户）
- 支持Docker容器化部署
- 完整的日志记录

## 安装要求

- Python 3.6+
- requests库

## 快速开始

### 配置

1. 编辑`config.ini`文件，填入您的企业微信配置：

```ini
[server]
# UDP服务器配置
host = 0.0.0.0  # 监听所有网络接口
port = 9999     # UDP端口
buffer_size = 8192  # 缓冲区大小

[wechat]
# 企业微信配置（需要企业管理员权限创建应用）
enable = true                  # 是否启用企业微信应用推送
corpid = your_corpid           # 企业ID
corpsecret = your_corpsecret   # 应用的凭证密钥
agentid = your_agentid         # 应用ID
touser = @all                  # 接收消息的用户，@all表示所有人

[webhook]
# 企业微信群机器人webhook配置（普通用户可用）
enable = true                  # 是否启用webhook推送
url = https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=your_webhook_key  # webhook地址
```

### 直接运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务器
python udp_server.py
```

### Docker部署

```bash
# 构建Docker镜像
docker build -t udp-alert-server .

# 运行容器
docker run -d --name alert-server -p 9999:9999/udp udp-alert-server
```

## 测试

使用提供的测试客户端发送测试消息：

```bash
# 发送默认测试消息
python test_client.py

# 发送自定义消息
python test_client.py "这是一条测试告警消息"
```

## 企业微信推送配置说明

本服务支持两种企业微信推送方式：

### 1. 企业微信应用推送（需要管理员权限）

需要企业管理员在企业微信管理后台创建应用，并获取相关配置参数：
- 登录[企业微信管理后台](https://work.weixin.qq.com/wework_admin/)
- 创建应用并获取企业ID(corpid)、应用ID(agentid)和应用密钥(corpsecret)
- 在config.ini中填入相关参数
- 设置`enable = true`启用企业微信应用推送，设置`enable = false`禁用

### 2. 企业微信群机器人webhook推送（普通用户可用）

普通用户可以在企业微信群中添加机器人，获取webhook地址：
1. 进入企业微信群聊
2. 点击右上角的设置图标
3. 选择「群机器人」
4. 点击「添加」，选择「自定义」机器人
5. 填写机器人名称，点击「添加」
6. 复制生成的webhook地址，格式为：`https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx`
7. 将此地址填入config.ini的webhook部分

## 集成到监控系统

### Zabbix集成

在Zabbix中，您可以创建一个媒介类型，使用脚本发送UDP消息到此服务器。

示例脚本：

```bash
#!/bin/bash
HOST="udp-server-ip"
PORT=9999
MESSAGE="{\"alert_name\":\"$1\",\"host\":\"$2\",\"severity\":\"$3\",\"value\":\"$4\",\"time\":\"$5\"}"

echo -n "$MESSAGE" > /dev/udp/$HOST/$PORT
```

### Prometheus AlertManager集成

在AlertManager的配置中，您可以使用webhook接收器，然后通过自定义脚本将告警转发到UDP服务器。

## 日志

日志文件存储在`logs/udp_server.log`，使用轮转方式管理，每个日志文件最大10MB，保留5个备份文件。

## 许可证

MIT