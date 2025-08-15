#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import socket
import json
import logging
import time
import requests
import configparser
import os
import asyncio
import concurrent.futures
import threading
import queue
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
        
        # 使用线程池执行HTTP请求
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(requests.get, token_url)
            response = future.result()
            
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
        
        # 使用线程池执行HTTP请求
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(requests.post, send_url, json=data)
            response = future.result()
            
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

# 异步发送消息到企业微信应用
async def async_send_to_wechat(message, logger, config):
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
        token_result = await async_http_request('get', token_url, logger=logger)
        access_token = token_result.get('access_token')
        
        if not access_token:
            logger.error(f"获取企业微信访问令牌失败: {token_result}")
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
        
        result = await async_http_request('post', send_url, json_data=data, logger=logger)
        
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
        
        # 使用线程池执行HTTP请求
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(requests.post, webhook_url, json=data)
            response = future.result()
            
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

# 异步发送消息到企业微信群机器人webhook
async def async_send_to_webhook(message, logger, config):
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
        
        # 发送异步请求
        result = await async_http_request('post', webhook_url, json_data=data, logger=logger)
        
        if result.get('errcode') == 0:
            logger.info("消息已成功发送到企业微信群机器人")
            return True
        else:
            logger.error(f"发送消息到企业微信群机器人失败: {result}")
            return False
            
    except Exception as e:
        logger.error(f"发送消息到企业微信群机器人时发生错误: {str(e)}")
        return False

# 消息处理工作线程函数
def message_worker(message_queue, logger, config):
    # 创建事件循环
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    while True:
        try:
            # 从队列获取消息
            message, addr = message_queue.get()
            if message is None:  # 终止信号
                break
                
            logger.info(f"处理来自 {addr} 的消息")
            
            # 使用异步函数处理消息
            loop.run_until_complete(process_message_async(message, addr, logger, config))
                
        except Exception as e:
            logger.error(f"工作线程处理消息时发生错误: {str(e)}")
        finally:
            # 标记任务完成
            message_queue.task_done()
    
    # 关闭事件循环
    loop.close()

# 异步处理消息
async def process_message_async(message, addr, logger, config):
    try:
        tasks = []
        
        # 发送到企业微信应用
        if config.has_section('wechat') and config.getboolean('wechat', 'enable', fallback=False):
            tasks.append(async_send_to_wechat(message, logger, config))
        
        # 发送到企业微信群机器人webhook
        if config.has_section('webhook') and config.getboolean('webhook', 'enable', fallback=False):
            tasks.append(async_send_to_webhook(message, logger, config))
        
        # 并行执行所有任务
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"异步任务 {i} 执行失败: {str(result)}")
                elif result is False:
                    logger.warning(f"异步任务 {i} 返回失败状态")
    
    except Exception as e:
        logger.error(f"异步处理消息时发生错误: {str(e)}")

# 异步发送HTTP请求
async def async_http_request(method, url, json_data=None, logger=None):
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            if method.lower() == 'get':
                async with session.get(url) as response:
                    return await response.json()
            elif method.lower() == 'post':
                async with session.post(url, json=json_data) as response:
                    return await response.json()
    except Exception as e:
        if logger:
            logger.error(f"异步HTTP请求错误: {str(e)}")
        return {"errcode": -1, "errmsg": str(e)}

# 主UDP服务器
def start_udp_server(logger, config):
    # 获取UDP服务器配置
    host = config.get('server', 'host')
    port = config.getint('server', 'port')
    buffer_size = config.getint('server', 'buffer_size')
    
    # 获取工作线程数量和队列大小
    worker_threads = config.getint('server', 'worker_threads', fallback=4)
    max_queue_size = config.getint('server', 'max_queue_size', fallback=100)
    
    # 创建消息队列
    message_queue = queue.Queue(maxsize=max_queue_size)
    
    # 创建工作线程池
    workers = []
    for _ in range(worker_threads):
        worker = threading.Thread(
            target=message_worker,
            args=(message_queue, logger, config),
            daemon=True
        )
        worker.start()
        workers.append(worker)
    
    # 创建UDP套接字
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((host, port))
    
    logger.info(f"UDP服务器已启动，监听 {host}:{port}，工作线程数: {worker_threads}")
    
    try:
        while True:
            # 接收数据
            data, addr = server_socket.recvfrom(buffer_size)
            received_time = time.strftime("%Y-%m-%d %H:%M:%S")
            
            try:
                # 尝试解码为UTF-8
                message = data.decode('utf-8')
                logger.info(f"从 {addr} 接收到消息: {message}")
                
                # 将消息放入队列，由工作线程处理
                message_queue.put((message, addr))
                
            except UnicodeDecodeError:
                logger.error(f"无法解码接收到的数据: {data}")
    
    except KeyboardInterrupt:
        logger.info("服务器正在关闭...")
        
        # 向所有工作线程发送终止信号
        for _ in workers:
            message_queue.put((None, None))
            
        # 等待所有工作线程结束
        for worker in workers:
            worker.join()
            
    finally:
        server_socket.close()
        logger.info("服务器已关闭")

# 主函数
def main():
    logger = setup_logger()
    
    try:
        config = load_config()
        
        # 检查配置文件中是否有worker_threads和max_queue_size配置
        if not config.has_option('server', 'worker_threads'):
            logger.warning("配置文件中未找到worker_threads配置，将使用默认值4")
            config.set('server', 'worker_threads', '4')
            
        if not config.has_option('server', 'max_queue_size'):
            logger.warning("配置文件中未找到max_queue_size配置，将使用默认值100")
            config.set('server', 'max_queue_size', '100')
        
        # 启动UDP服务器
        start_udp_server(logger, config)
    except Exception as e:
        logger.error(f"启动服务器时发生错误: {str(e)}")

if __name__ == "__main__":
    main()