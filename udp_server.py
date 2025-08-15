#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import socket
import json
import logging
import time
import requests
import configparser
import os
from logging.handlers import RotatingFileHandler

# 配置日志
def setup_logger():
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, 'udp_server.log')
    
    logger = logging.getLogger('udp_server')
    logger.setLevel(logging.INFO)
    
    # 创建一个rotating file handler，最大10MB，保留5个备份
    handler = RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    
    # 添加控制台输出
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    logger.addHandler(console_handler)
    
    return logger

# 读取配置文件
def load_config():
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    config.read(config_path, encoding='utf-8')
    return config

# 格式化消息内容
def format_message(message):
    try:
        msg_data = json.loads(message)
        # 构建更友好的消息格式
        formatted_message = f"告警通知:\n"
        for key, value in msg_data.items():
            formatted_message += f"{key}: {value}\n"
        return formatted_message
    except json.JSONDecodeError:
        # 如果不是JSON，直接使用原始消息
        return message

# 发送消息到企业微信应用
def send_to_wechat(message, logger, config):
    try:
        # 检查企业微信应用是否启用
        if not config.getboolean('wechat', 'enable', fallback=False):
            logger.info("企业微信应用推送未启用")
            return False
            
        # 获取企业微信配置
        corpid = config.get('wechat', 'corpid')
        corpsecret = config.get('wechat', 'corpsecret')
        agentid = config.get('wechat', 'agentid')
        touser = config.get('wechat', 'touser')
        
        # 获取访问令牌
        token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={corpsecret}"
        response = requests.get(token_url)
        access_token = response.json().get('access_token')
        
        if not access_token:
            logger.error(f"获取企业微信访问令牌失败: {response.json()}")
            return False
        
        # 发送消息
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
        
        # 格式化消息
        formatted_message = format_message(message)
        
        data = {
            "touser": touser,
            "msgtype": "text",
            "agentid": agentid,
            "text": {
                "content": formatted_message
            },
            "safe": 0
        }
        
        response = requests.post(send_url, json=data)
        result = response.json()
        
        if result.get('errcode') == 0:
            logger.info("消息已成功发送到企业微信应用")
            return True
        else:
            logger.error(f"发送消息到企业微信应用失败: {result}")
            return False
            
    except Exception as e:
        logger.error(f"发送消息到企业微信应用时发生错误: {str(e)}")
        return False

# 发送消息到企业微信群机器人webhook
def send_to_webhook(message, logger, config):
    try:
        # 检查webhook是否启用
        if not config.getboolean('webhook', 'enable', fallback=False):
            logger.info("企业微信webhook推送未启用")
            return False
            
        # 获取webhook配置
        webhook_url = config.get('webhook', 'url')
        
        # 格式化消息
        formatted_message = format_message(message)
        
        # 构建webhook请求数据
        data = {
            "msgtype": "text",
            "text": {
                "content": formatted_message
            }
        }
        
        # 发送请求
        response = requests.post(webhook_url, json=data)
        result = response.json()
        
        if result.get('errcode') == 0:
            logger.info("消息已成功发送到企业微信群机器人")
            return True
        else:
            logger.error(f"发送消息到企业微信群机器人失败: {result}")
            return False
            
    except Exception as e:
        logger.error(f"发送消息到企业微信群机器人时发生错误: {str(e)}")
        return False

# 主UDP服务器
def start_udp_server(logger, config):
    # 获取UDP服务器配置
    host = config.get('server', 'host')
    port = config.getint('server', 'port')
    buffer_size = config.getint('server', 'buffer_size')
    
    # 创建UDP套接字
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((host, port))
    
    logger.info(f"UDP服务器已启动，监听 {host}:{port}")
    
    try:
        while True:
            # 接收数据
            data, addr = server_socket.recvfrom(buffer_size)
            received_time = time.strftime("%Y-%m-%d %H:%M:%S")
            
            try:
                # 尝试解码为UTF-8
                message = data.decode('utf-8')
                logger.info(f"从 {addr} 接收到消息: {message}")
                
                # 发送到企业微信应用
                try:
                    if config.has_section('wechat') and config.getboolean('wechat', 'enable', fallback=False):
                        send_result = send_to_wechat(message, logger, config)
                        if not send_result:
                            logger.warning("发送到企业微信应用失败")
                except Exception as e:
                    logger.error(f"尝试发送到企业微信应用时出错: {str(e)}")
                
                # 发送到企业微信群机器人webhook
                try:
                    if config.has_section('webhook') and config.getboolean('webhook', 'enable', fallback=False):
                        webhook_result = send_to_webhook(message, logger, config)
                        if not webhook_result:
                            logger.warning("发送到企业微信群机器人失败")
                except Exception as e:
                    logger.error(f"尝试发送到企业微信群机器人时出错: {str(e)}")
                
            except UnicodeDecodeError:
                logger.error(f"无法解码接收到的数据: {data}")
    
    except KeyboardInterrupt:
        logger.info("服务器正在关闭...")
    finally:
        server_socket.close()
        logger.info("服务器已关闭")

# 主函数
def main():
    logger = setup_logger()
    
    try:
        config = load_config()
        start_udp_server(logger, config)
    except Exception as e:
        logger.error(f"启动服务器时发生错误: {str(e)}")

if __name__ == "__main__":
    main()