#!/usr/bin/env python3
"""
AI-NAS 控制中心 CLI 入口
"""

import sys
import argparse
from pathlib import Path

from ai_nas_control.core.control_manager import ControlManager
from ai_nas_control.api.server import ControlAPIServer

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AI-NAS 控制中心")
    parser.add_argument("--control", action="store_true", help="启动控制中心")
    parser.add_argument("--upgrade", action="store_true", help="启动升级服务器")
    parser.add_argument("--check", action="store_true", help="检查更新")
    parser.add_argument("--version", action="store_true", help="显示版本信息")
    
    args = parser.parse_args()
    
    if args.version:
        print("AI-NAS Control Center v1.0.0")
        return 0
    
    if args.check:
        # 命令行模式检查更新
        import asyncio
        async def check_updates():
            manager = ControlManager()
            result = await manager.execute_module_command('upgrade', 'check_updates')
            if result.get('has_update'):
                print(f"发现新版本: {result['latest_version']}")
                print(f"当前版本: {result['current_version']}")
                print(f"更新内容: {result.get('release_notes', '无')}")
            else:
                print("已是最新版本")
                if result.get('current_version'):
                    print(f"当前版本: {result['current_version']}")
        
        asyncio.run(check_updates())
        return 0
    
    if args.upgrade:
        # 启动升级服务器（兼容模式）
        from ai_nas_control.modules.upgrade.ui.web_ui import UpgradeServerThread, UpgradeUIConfig, wait_for_server, check_port_available
        
        config = UpgradeUIConfig()
        
        # 检查端口是否可用
        if not check_port_available(config.SERVER_HOST, config.SERVER_PORT):
            print(f"端口 {config.SERVER_PORT} 已被占用，请稍后再试")
            return 1
        
        # 启动服务器线程
        server_thread = UpgradeServerThread(config.SERVER_HOST, config.SERVER_PORT)
        server_thread.start()
        
        # 等待服务器启动
        if wait_for_server(config.SERVER_HOST, config.SERVER_PORT, config.STARTUP_TIMEOUT):
            print(f"升级服务器已启动: http://{config.SERVER_HOST}:{config.SERVER_PORT}")
            print("按 Ctrl+C 停止服务器")
            
            try:
                # 保持服务器运行
                while server_thread.is_alive():
                    import time
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n正在停止服务器...")
                return 0
        else:
            print("服务器启动失败")
            return 1
    
    if args.control:
        # 启动控制中心
        import asyncio
        async def start_control():
            server = ControlAPIServer()
            await server.start()
        
        asyncio.run(start_control())
        return 0
    
    # 默认启动控制中心
    import asyncio
    async def start_control():
        server = ControlAPIServer()
        await server.start()
    
    asyncio.run(start_control())
    return 0

if __name__ == '__main__':
    sys.exit(main())