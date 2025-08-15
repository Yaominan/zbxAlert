#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import socket
import json
import sys
import configparser
import os

def load_config():
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    config.read(config_path, encoding='utf-8')
    return config

def send_udp_message(message, host, port):
    # 创建UDP客户端套接字
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        # 发送消息
        client_socket.sendto(message.encode('utf-8'), (host, port))
        print(f"消息已发送到 {host}:{port}")
    except Exception as e:
        print(f"发送消息时发生错误: {str(e)}")
    finally:
        client_socket.close()

def main():
    # 加载配置
    try:
        config = load_config()
        host = config.get('server', 'host')
        port = config.getint('server', 'port')
        
        # 如果host是0.0.0.0，则使用localhost进行测试
        if host == '0.0.0.0':
            host = 'localhost'
        
        # 检查命令行参数
        if len(sys.argv) > 1:
            # 使用命令行参数作为消息
            message = ' '.join(sys.argv[1:])
        else:
            # 使用示例JSON消息
            message = json.dumps({
                "alert_name": "服务器CPU使用率过高",
                "host": "web-server-01",
                "severity": "高",
                "value": "CPU使用率: 92%",
                "time": "2023-05-15 14:30:45"
            }, ensure_ascii=False)
        
        # 发送消息
        send_udp_message(message, host, port)
        
        # 显示推送配置信息
        print("\n推送配置信息:")
        if config.has_section('wechat') and config.get('wechat', 'corpid') != 'your_corpid':
            print("- 企业微信应用推送: 已配置")
        else:
            print("- 企业微信应用推送: 未配置或使用默认值")
            
        if config.has_section('webhook') and config.getboolean('webhook', 'enable', fallback=False):
            print("- 企业微信群机器人推送: 已启用")
        else:
            print("- 企业微信群机器人推送: 未启用")
        
    except Exception as e:
        print(f"错误: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())