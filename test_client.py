#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import print_function
import socket
import json
import sys
try:
    import configparser
except ImportError:
    import ConfigParser as configparser
import os

def load_config():
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
    
    if not os.path.exists(config_path):
        raise IOError("配置文件不存在: {0}".format(config_path))
    
    # Python 2.7兼容性处理
    try:
        config.read(config_path, encoding='utf-8')  # Python 3
    except TypeError:
        with open(config_path, 'r') as f:
            config.readfp(f)  # Python 2
    return config

def send_udp_message(message, host, port):
    # 创建UDP客户端套接字
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        # 发送消息
        # Python 2.7兼容性处理
        if sys.version_info[0] >= 3:
            client_socket.sendto(message.encode('utf-8'), (host, port))
        else:
            # Python 2中，如果message已经是str类型，不需要encode
            if isinstance(message, unicode):
                message = message.encode('utf-8')
            client_socket.sendto(message, (host, port))
        print("消息已发送到 {0}:{1}".format(host, port))
    except Exception as e:
        print("发送消息时发生错误: {0}".format(str(e)))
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
            # Python 2.7兼容性处理
            alert_data = {
                "alert_name": "服务器CPU使用率过高",
                "host": "web-server-01",
                "severity": "高",
                "value": "CPU使用率: 92%",
                "time": "2023-05-15 14:30:45"
            }
            
            # 确保Python 2中的中文字符正确处理
            if sys.version_info[0] < 3:
                # 在Python 2中，确保字典中的字符串是unicode类型
                for key, value in alert_data.items():
                    if isinstance(value, str):
                        alert_data[key] = value.decode('utf-8')
            
            message = json.dumps(alert_data, ensure_ascii=False)
        
        # 发送消息
        send_udp_message(message, host, port)
        
        # 显示推送配置信息
        print("\n推送配置信息:")
        # Python 2.7兼容性处理
        try:
            # Python 3
            if config.has_section('wechat') and config.getboolean('wechat', 'enable', fallback=False):
                print("- 企业微信应用推送: 已启用")
            else:
                print("- 企业微信应用推送: 未启用")
                
            if config.has_section('webhook') and config.getboolean('webhook', 'enable', fallback=False):
                print("- 企业微信群机器人推送: 已启用")
            else:
                print("- 企业微信群机器人推送: 未启用")
        except TypeError:
            # Python 2 没有fallback参数
            if config.has_section('wechat') and config.has_option('wechat', 'enable') and config.get('wechat', 'enable').lower() == 'true':
                print("- 企业微信应用推送: 已启用")
            else:
                print("- 企业微信应用推送: 未启用")
                
            if config.has_section('webhook') and config.has_option('webhook', 'enable') and config.get('webhook', 'enable').lower() == 'true':
                print("- 企业微信群机器人推送: 已启用")
            else:
                print("- 企业微信群机器人推送: 未启用")
        
    except Exception as e:
        print("错误: {0}".format(str(e)))
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())