#!/usr/bin/env python3
"""
AI-NAS 升级系统启动器
支持配置化启动
"""

import sys
import argparse
import threading
import time
import webbrowser
from pathlib import Path

from ai_nas_upgrade.ui.web_ui import UpgradeServerThread, UpgradeUIConfig, wait_for_server, check_port_available
import logging

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

def start_server_only(download_dir=None):
    """仅启动服务器，不创建窗口"""
    logger = logging.getLogger("upgrade_server")
    
    # 如果指定了下载目录，更新配置
    if download_dir:
        from config import config
        config.download_dir = Path(download_dir)
        config.download_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"设置下载目录: {config.download_dir}")
    
    logger.info("=" * 60)
    logger.info("AI-NAS Upgrade Server Starting...")
    logger.info("=" * 60)
    
    # 检查端口是否被占用
    if not check_port_available(
        UpgradeUIConfig.SERVER_HOST, 
        UpgradeUIConfig.SERVER_PORT
    ):
        logger.warning(f"Port {UpgradeUIConfig.SERVER_PORT} is already in use.")
        server_url = f"http://{UpgradeUIConfig.SERVER_HOST}:{UpgradeUIConfig.SERVER_PORT}"
        logger.info(f"Server already running at: {server_url}")
        return server_url
    
    # 启动后台服务器
    logger.info("Starting upgrade server...")
    server_thread = UpgradeServerThread(
        UpgradeUIConfig.SERVER_HOST, 
        UpgradeUIConfig.SERVER_PORT
    )
    server_thread.start()
    
    # 等待服务器准备就绪
    if not server_thread.is_ready.wait(timeout=5):
        logger.error("Upgrade server thread failed to initialize")
        sys.exit(1)
    
    # 等待服务器实际可用
    if not wait_for_server(
        UpgradeUIConfig.SERVER_HOST,
        UpgradeUIConfig.SERVER_PORT,
        UpgradeUIConfig.STARTUP_TIMEOUT
    ):
        logger.error("Failed to start upgrade server. Exiting...")
        sys.exit(1)
    
    server_url = f"http://{UpgradeUIConfig.SERVER_HOST}:{UpgradeUIConfig.SERVER_PORT}"
    logger.info(f"Upgrade server started at: {server_url}")
    
    return server_url

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AI-NAS 升级系统")
    parser.add_argument("--ui", action="store_true", help="启动升级界面")
    parser.add_argument("--server", action="store_true", help="仅启动服务器")
    parser.add_argument("--browser", action="store_true", help="启动服务器并打开浏览器")
    parser.add_argument("--check", action="store_true", help="检查更新")
    parser.add_argument("--version", action="store_true", help="显示版本信息")
    parser.add_argument("--download-dir", type=str, help="设置下载目录")
    
    args = parser.parse_args()
    
    if args.version:
        print("AI-NAS 升级系统 v1.0.0")
        return 0
    
    if args.check:
        # 命令行模式检查更新
        import asyncio
        from ai_nas_upgrade.core.upgrade_manager import UpgradeManager
        
        # 如果指定了下载目录，更新配置
        if args.download_dir:
            from config import config
            config.download_dir = Path(args.download_dir)
            config.download_dir.mkdir(parents=True, exist_ok=True)
            print(f"设置下载目录: {config.download_dir}")
        
        async def check_updates():
            manager = UpgradeManager()
            result = await manager.check_updates()
            if result.get('has_update'):
                print(f"发现新版本: {result['latest_version']}")
                print(f"当前版本: {result['current_version']}")
                print(f"更新内容: {result.get('release_notes', '无')}")
                print(f"下载地址: {result.get('download_url', '无')}")
                print(f"文件大小: {result.get('file_size', 0)} bytes")
            else:
                print("已是最新版本")
                if result.get('current_version'):
                    print(f"当前版本: {result['current_version']}")
        
        asyncio.run(check_updates())
        return 0
    
    # 设置日志
    setup_logging()
    
    if args.server or args.browser:
        # 启动服务器
        server_url = start_server_only(args.download_dir)
        
        if args.browser:
            # 打开浏览器
            print(f"正在打开浏览器: {server_url}")
            webbrowser.open(server_url)
        
        # 保持服务器运行
        try:
            print(f"升级服务器运行在: {server_url}")
            print("按 Ctrl+C 停止服务器")
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在停止服务器...")
            return 0
    
    if args.ui:
        # 尝试启动桌面界面，如果失败则使用浏览器模式
        try:
            # 启动UI服务器
            start_ui_server()
        except Exception as e:
            print(f"桌面界面启动失败: {e}")
            print("切换到浏览器模式...")
            server_url = start_server_only(args.download_dir)
            print(f"升级服务器运行在: {server_url}")
            print("请在浏览器中打开上述地址")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n正在停止服务器...")
        return 0
    
    # 默认启动浏览器模式
    server_url = start_server_only(args.download_dir)
    print(f"升级服务器运行在: {server_url}")
    print("请在浏览器中打开上述地址")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在停止服务器...")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
