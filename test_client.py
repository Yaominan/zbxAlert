#!/usr/bin/env python
# -*- coding: utf-8 -*-

import socket
import json
import sys
import datetime
import argparse
import logging
try:
    import configparser
except ImportError:
    import ConfigParser as configparser
import os

# 配置日志
def setup_logger(log_level='info', log_file=None, max_bytes=10*1024*1024, backup_count=3):
    # 设置日志级别
    level_map = {
        'debug': logging.DEBUG,
        'info': logging.INFO,
        'warning': logging.WARNING,
        'error': logging.ERROR,
        'critical': logging.CRITICAL
    }
    log_level = log_level.lower()
    level = level_map.get(log_level, logging.INFO)
    
    # 创建日志记录器
    logger = logging.getLogger('udp_client')
    logger.setLevel(level)
    
    # 清除已有的处理器
    if logger.handlers:
        for handler in logger.handlers:
            logger.removeHandler(handler)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', 
                                 datefmt='%Y-%m-%d %H:%M:%S')
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    
    # 添加控制台处理器到日志记录器
    logger.addHandler(console_handler)
    
    # 创建文件处理器
    is_new_file = False
    try:
        # 确定日志文件路径
        if not log_file:
            log_file = 'client.log'
            
            # 如果是打包后的可执行文件，使用可执行文件所在目录
            if getattr(sys, 'frozen', False):
                executable_dir = os.path.dirname(sys.executable)
                log_file = os.path.join(executable_dir, 'client.log')
            else:
                # 否则使用脚本所在目录
                script_dir = os.path.dirname(os.path.abspath(__file__))
                log_file = os.path.join(script_dir, 'client.log')
        
        # 确保日志文件所在目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 检查日志文件是否是新创建的
        is_new_file = not os.path.exists(log_file) or os.path.getsize(log_file) == 0
        
        # 创建轮转文件处理器，处理Python 2.7兼容性
        try:
            # 尝试导入RotatingFileHandler
            from logging.handlers import RotatingFileHandler
            
            if sys.version_info[0] >= 3:
                file_handler = RotatingFileHandler(
                    log_file, 
                    maxBytes=max_bytes, 
                    backupCount=backup_count,
                    encoding='utf-8'
                )
            else:
                # Python 2.7不支持encoding参数
                file_handler = RotatingFileHandler(
                    log_file, 
                    maxBytes=max_bytes, 
                    backupCount=backup_count
                )
        except (ImportError, AttributeError):
            # 如果导入失败，使用普通FileHandler
            if sys.version_info[0] >= 3:
                file_handler = logging.FileHandler(log_file, encoding='utf-8')
            else:
                # Python 2.7不支持encoding参数
                file_handler = logging.FileHandler(log_file)
        
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        
        # 添加文件处理器到日志记录器
        logger.addHandler(file_handler)
        
        # 只在日志文件是新创建的时候记录日志文件位置
        if is_new_file:
            logger.info("日志文件位置: {0}".format(os.path.abspath(log_file)))
    except Exception as e:
        # 如果创建文件处理器失败，只记录到控制台
        logger.warning("无法创建日志文件: {0}".format(str(e)))
    
    return logger, is_new_file

# 全局日志记录器
# 初始化为None，将在main函数中根据命令行参数进行设置
logger = None

def get_current_time():
    # 获取当前时间，格式化为字符串
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def log_message(message, level='info'):
    # 记录日志消息
    global logger
    
    # 如果logger尚未初始化，使用print函数输出消息
    if logger is None:
        print("{0} - {1}".format(level.upper(), message))
        return
    
    # 根据级别记录日志
    if level.lower() == 'debug':
        logger.debug(message)
    elif level.lower() == 'warning':
        logger.warning(message)
    elif level.lower() == 'error':
        logger.error(message)
    elif level.lower() == 'critical':
        logger.critical(message)
    else:
        logger.info(message)

def load_config(config_file=None, silent=False):
    config = configparser.ConfigParser()
    
    # 默认配置
    default_config = '''
[server]
# UDP服务器配置
host = 0.0.0.0
port = 9999
buffer_size = 8192
'''
    
    # 尝试多个位置查找配置文件
    config_paths = []
    
    # 1. 如果命令行指定了配置文件，优先使用
    if config_file and os.path.exists(config_file):
        config_paths.append(config_file)
    
    # 2. 查找当前目录
    config_paths.append(os.path.join(os.getcwd(), 'config.ini'))
    
    # 3. 查找脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_paths.append(os.path.join(script_dir, 'config.ini'))
    
    # 4. 查找用户主目录
    home_dir = os.path.expanduser("~")
    config_paths.append(os.path.join(home_dir, '.zbxalert', 'config.ini'))
    
    # 5. 如果是打包后的可执行文件，查找可执行文件所在目录
    if getattr(sys, 'frozen', False):
        executable_dir = os.path.dirname(sys.executable)
        config_paths.append(os.path.join(executable_dir, 'config.ini'))
    
    # 尝试读取配置文件
    config_found = False
    loaded_path = None
    for path in config_paths:
        if os.path.exists(path):
            try:
                # Python 2.7兼容性处理
                try:
                    config.read(path, encoding='utf-8')  # Python 3
                except TypeError:
                    with open(path, 'r') as f:
                        config.readfp(f)  # Python 2
                if not silent:
                    print("已加载配置文件: {0}".format(path))
                loaded_path = path
                config_found = True
                break
            except Exception as e:
                if not silent:
                    print("读取配置文件 {0} 时出错: {1}".format(path, str(e)))
    
    # 如果没有找到配置文件，使用默认配置
    if not config_found:
        if not silent:
            print("未找到配置文件，使用默认配置")
        if sys.version_info[0] >= 3:
            config.read_string(default_config)
        else:
            # Python 2.7兼容性处理
            from io import StringIO
            config.readfp(StringIO(default_config))
    
    return config, loaded_path

def check_host_reachable(host, port, timeout=1):
    # 检查主机是否可达
    # 使用ping命令检查主机是否在线
    import subprocess
    import platform
    
    # 根据操作系统确定ping命令参数
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    # 构建ping命令
    command = ['ping', param, '1', host]
    
    try:
        # 执行ping命令
        return subprocess.call(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) == 0
    except Exception as e:
        # 如果ping命令执行失败，尝试使用socket连接
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            s.connect((host, int(port)))
            s.close()
            return True
        except Exception:
            return False

def send_udp_message(message, host, port, skip_check=False):
    # 创建UDP客户端套接字
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        # 检查主机是否可达（除非skip_check为True）
        host_reachable = True
        if not skip_check:
            host_reachable = check_host_reachable(host, port)
            if not host_reachable:
                log_message("警告: 目标主机 {0}:{1} 不可达，主机可能不在线或网络不通".format(host, port), 'warning')
                log_message("将尝试发送消息，但无法保证消息能够送达", 'warning')            
        
        # 发送消息
        # Python 2.7兼容性处理
        if sys.version_info[0] >= 3:
            client_socket.sendto(message.encode('utf-8'), (host, port))
        else:
            # Python 2中，如果message已经是str类型，不需要encode
            if isinstance(message, unicode):
                message = message.encode('utf-8')
            client_socket.sendto(message, (host, port))
        
        if host_reachable:
            log_message("消息已发送到 {0}:{1}".format(host, port), 'info')
        else:
            log_message("消息已尝试发送到 {0}:{1}，但目标主机不可达".format(host, port), 'warning')
        log_message(message, 'info')
    except Exception as e:
        log_message("发送消息时发生错误: {0}".format(str(e)), 'error')
    finally:
        client_socket.close()

def create_default_config(config_path):
    """创建默认配置文件"""
    default_config = '''
[server]
# UDP服务器配置
host = 0.0.0.0
port = 9999
buffer_size = 8192

[logging]
# 日志配置
log_level = info
log_file = client.log
max_bytes = 10485760
backup_count = 3
'''
    
    try:
        # 确保目录存在
        config_dir = os.path.dirname(config_path)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir)
            
        # 写入配置文件，处理Python 2.7兼容性
        if sys.version_info[0] >= 3:
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(default_config)
        else:
            # Python 2.7
            with open(config_path, 'w') as f:
                f.write(default_config.encode('utf-8'))
                
        log_message("已创建默认配置文件: {0}".format(config_path), 'info')
        return True
    except Exception as e:
        log_message("创建配置文件失败: {0}".format(str(e)), 'error')
        return False

def parse_arguments():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='UDP告警推送客户端')
    parser.add_argument('-s', '--server', help='服务器地址，例如：192.168.10.20')
    parser.add_argument('-p', '--port', type=int, help='服务器端口，例如：9999')
    parser.add_argument('-m', '--message', help='要发送的消息')
    parser.add_argument('-j', '--json', action='store_true', help='以JSON格式发送示例告警消息')
    parser.add_argument('-f', '--force', action='store_true', help='强制发送消息，不检查主机是否可达')
    parser.add_argument('-c', '--config', help='指定配置文件路径')
    parser.add_argument('--create-config', help='创建默认配置文件到指定路径')
    parser.add_argument('--log-level', choices=['debug', 'info', 'warning', 'error', 'critical'],
                      default='info', help='设置日志级别，默认为info')
    parser.add_argument('--log-file', help='指定日志文件路径，默认为脚本目录下的client.log')
    
    # 如果没有参数，显示帮助信息
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)
        
    return parser.parse_args()

def main():
    # 解析命令行参数
    args = parse_arguments()
    
    # 如果指定了创建配置文件
    if args.create_config:
        create_default_config(args.create_config)
        return 0
    
    try:
        # 初始化全局日志记录器
        global logger
        
        # 尝试从配置文件中读取日志配置
        log_level = args.log_level
        log_file = args.log_file
        max_bytes = 10*1024*1024  # 默认10MB
        backup_count = 3  # 默认3个备份
        
        # 加载配置，如果指定了配置文件路径，则使用指定的配置文件
        # 使用silent=True避免在配置加载阶段输出日志
        config, loaded_path = load_config(args.config, silent=True)
        
        # 如果配置文件中有日志配置，则使用配置文件中的值
        if config.has_section('logging'):
            if not args.log_level and config.has_option('logging', 'log_level'):
                log_level = config.get('logging', 'log_level')
            if not args.log_file and config.has_option('logging', 'log_file'):
                log_file = config.get('logging', 'log_file')
            if config.has_option('logging', 'max_bytes'):
                try:
                    max_bytes = config.getint('logging', 'max_bytes')
                except (ValueError, TypeError):
                    pass
            if config.has_option('logging', 'backup_count'):
                try:
                    backup_count = config.getint('logging', 'backup_count')
                except (ValueError, TypeError):
                    pass
        
        # 初始化日志记录器
        logger, is_new_file = setup_logger(
            log_level=log_level,
            log_file=log_file,
            max_bytes=max_bytes,
            backup_count=backup_count
        )
        
        # 只在日志文件是新创建的时候记录配置文件加载信息
        if is_new_file:
            if loaded_path:
                log_message("已加载配置文件: {0}".format(loaded_path), 'info')
            else:
                log_message("未找到配置文件，使用默认配置", 'warning')
        
        # 确定服务器地址和端口
        host = args.server if args.server else config.get('server', 'host')
        port = args.port if args.port else config.getint('server', 'port')
        
        # 如果host是0.0.0.0，则使用localhost进行测试
        if host == '0.0.0.0':
            host = 'localhost'
        
        # 确定要发送的消息
        if args.message:
            # 使用命令行参数指定的消息
            message = args.message
        elif args.json:
            # 使用示例JSON消息
            # Python 2.7兼容性处理
            alert_data = {
                "alert_name": "服务器CPU使用率过高",
                "host": "web-server-01",
                "severity": "高",
                "value": "CPU使用率: 92%",
                "time": get_current_time()
            }
            
            # 确保Python 2中的中文字符正确处理
            if sys.version_info[0] < 3:
                # 在Python 2中，确保字典中的字符串是unicode类型
                for key, value in alert_data.items():
                    if isinstance(value, str):
                        alert_data[key] = value.decode('utf-8')
            
            message = json.dumps(alert_data, ensure_ascii=False)
        else:
            log_message("错误: 请指定要发送的消息，使用 -m 或 --message 参数", 'error')
            return 1
        
        # 发送消息，如果指定了--force参数，则跳过主机可达性检查
        send_udp_message(message, host, port, skip_check=args.force)
        
    except Exception as e:
        log_message("错误: {0}".format(str(e)), 'error')
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())