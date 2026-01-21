#!/usr/bin/env python3
"""
AI-NAS 控制中心主启动器
统一管理系统各个功能模块
"""

import sys
import argparse
import threading
import time
import webbrowser
import asyncio
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent

# 导入核心模块
from ai_nas_control.core.control_manager import ControlManager
from ai_nas_control.api.server import ControlAPIServer
from ai_nas_control.modules.upgrade.core.upgrade_manager import UpgradeManager
from ai_nas_control.modules.upgrade.core.version_checker import VersionChecker
from ai_nas_control.modules.upgrade.core.downloader import Downloader
from ai_nas_control.modules.upgrade.core.installer import Installer
from ai_nas_control.modules.upgrade.config.settings import UpgradeConfig
from ai_nas_control.modules.monitor.core.monitor_manager import MonitorManager
from ai_nas_control.modules.monitor.core.config import config as monitor_config
from ai_nas_control.modules.monitor.api.server import MonitorAPIServer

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

def check_port_available(host: str, port: int) -> bool:
    """检查端口是否可用"""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            return result != 0
    except Exception:
        return False

def wait_for_server(host: str, port: int, timeout: int = 30) -> bool:
    """等待服务器启动"""
    import socket
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex((host, port))
                if result == 0:
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    
    return False

class ControlServerThread(threading.Thread):
    """控制服务器线程"""
    
    def __init__(self, host: str, port: int):
        super().__init__(daemon=True, name="Control-Server")
        self.host = host
        self.port = port
        self.server = None
        self.is_ready = threading.Event()
        self.logger = logging.getLogger("control_server")
    
    def run(self):
        """运行服务器"""
        try:
            self.logger.info(f"Starting control server on {self.host}:{self.port}")
            
            # 创建API服务器
            api_server = ControlAPIServer(self.host, self.port)
            
            # 标记服务器准备就绪
            self.is_ready.set()
            
            # 运行服务器（阻塞）
            asyncio.run(api_server.start())
            
        except Exception as e:
            self.logger.error(f"Server failed to start: {e}")
            raise

class MonitorServerThread(threading.Thread):
    """监控服务器线程"""
    
    def __init__(self, host: str, port: int):
        super().__init__(daemon=True, name="Monitor-Server")
        self.host = host
        self.port = port
        self.server = None
        self.is_ready = threading.Event()
        self.logger = logging.getLogger("monitor_server")
    
    def run(self):
        """运行监控服务器"""
        try:
            self.logger.info(f"Starting monitor server on {self.host}:{self.port}")
            
            # 创建监控API服务器
            self.server = MonitorAPIServer(self.host, self.port)
            
            # 标记服务器准备就绪
            self.is_ready.set()
            
            # 运行服务器（阻塞）
            asyncio.run(self.server.start())
            
        except Exception as e:
            self.logger.error(f"Monitor server failed to start: {e}")
            raise

def start_control_server(download_dir: str = None):
    """启动控制中心服务器"""
    setup_logging()
    logger = logging.getLogger("main")
    
    # 确保config目录下的服务文件存在（自动生成）
    try:
        upgrade_config = UpgradeConfig()
        config_dir = upgrade_config.ai_nas_control_root / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        
        upgrade_service_file = config_dir / "ai-nas-upgrade.service"
        main_service_file = config_dir / "ai-nas.service"
        
        if not upgrade_service_file.exists():
            logger.info("自动生成升级服务文件...")
            upgrade_service_content = generate_service_file_content('upgrade', upgrade_config)
            with open(upgrade_service_file, 'w', encoding='utf-8') as f:
                f.write(upgrade_service_content)
            logger.info(f"✅ 升级服务文件已生成: {upgrade_service_file}")
        
        if not main_service_file.exists():
            logger.info("自动生成主服务文件...")
            main_service_content = generate_service_file_content('main', upgrade_config)
            with open(main_service_file, 'w', encoding='utf-8') as f:
                f.write(main_service_content)
            logger.info(f"✅ 主服务文件已生成: {main_service_file}")
    except Exception as e:
        logger.warning(f"自动生成服务文件时出错: {e}，将跳过此步骤")
    
    # 配置参数（从环境变量读取，有默认值）
    import os
    host = os.getenv('CONTROL_HOST', '0.0.0.0')
    port = int(os.getenv('CONTROL_PORT', '8003'))
    
    # 如果指定了下载目录，更新升级模块配置
    if download_dir:
        try:
            config = UpgradeConfig()
            config.download_dir = Path(download_dir)
            logger.info(f"设置下载目录: {download_dir}")
        except Exception as e:
            logger.warning(f"设置下载目录失败: {e}")
    
    logger.info("=" * 60)
    logger.info("AI-NAS Control Center Starting...")
    logger.info("=" * 60)
    
    # 检查端口是否可用
    if not check_port_available(host, port):
        logger.error(f"端口 {port} 已被占用，请稍后再试")
        return 1
    
    # 启动服务器线程
    server_thread = ControlServerThread(host, port)
    server_thread.start()
    
    # 等待服务器启动
    if wait_for_server(host, port, 30):
        server_url = f"http://{host}:{port}"
        logger.info(f"控制中心已启动: {server_url}")
        print(f"控制中心运行在: {server_url}")
        print("按 Ctrl+C 停止服务器")
        
        try:
            # 保持服务器运行
            while server_thread.is_alive():
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("正在停止服务器...")
            print("\n正在停止服务器...")
            return 0
    else:
        logger.error("服务器启动失败")
        return 1

def generate_service_file_content(service_type: str, config: UpgradeConfig) -> str:
    """
    根据配置生成服务文件内容
    
    Args:
        service_type: 服务类型 ('upgrade' 或 'main')
        config: 升级配置对象
        
    Returns:
        服务文件内容字符串
    """
    if service_type == 'upgrade':
        # 升级服务文件模板
        working_directory = str(config.ai_nas_control_root)
        exec_start = f"{config.python_executable} {config.ai_nas_control_root / 'main.py'} --upgrade"
        
        return f"""[Unit]
Description=AI-NAS Upgrade System
After=network.target

[Service]
Type=simple
WorkingDirectory={working_directory}
ExecStart={exec_start}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
# 用户服务配置
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
NoNewPrivileges=true

[Install]
WantedBy=default.target
"""
    elif service_type == 'main':
        # 主服务文件模板
        working_directory = str(config.ai_nas_root)
        start_script_path = config.ai_nas_root / config.ai_nas_start_script
        exec_start = f"{config.bash_executable} {start_script_path}"
        
        return f"""[Unit]
Description=AI-NAS Main Application
After=network.target

[Service]
Type=simple
WorkingDirectory={working_directory}
ExecStart={exec_start}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
# 用户服务配置
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
NoNewPrivileges=true

[Install]
WantedBy=default.target
"""
    else:
        raise ValueError(f"未知的服务类型: {service_type}")

def register_user_service():
    """注册用户服务"""
    import subprocess
    import shutil
    
    logger = logging.getLogger("main")
    
    try:
        # 检查 systemctl 是否可用
        if not shutil.which('systemctl'):
            logger.error("systemctl 命令不可用，无法注册用户服务")
            return False
        
        # 加载配置
        config = UpgradeConfig()
        
        # 用户服务目录
        user_service_dir = Path.home() / ".config" / "systemd" / "user"
        
        # 创建用户服务目录
        user_service_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成并写入升级服务文件
        upgrade_service_content = generate_service_file_content('upgrade', config)
        upgrade_user_service_file = user_service_dir / "ai-nas-upgrade.service"
        with open(upgrade_user_service_file, 'w', encoding='utf-8') as f:
            f.write(upgrade_service_content)
        logger.info(f"升级服务文件已生成到: {upgrade_user_service_file}")
        
        # 生成并写入主服务文件
        main_service_content = generate_service_file_content('main', config)
        main_user_service_file = user_service_dir / "ai-nas.service"
        with open(main_user_service_file, 'w', encoding='utf-8') as f:
            f.write(main_service_content)
        logger.info(f"主服务文件已生成到: {main_user_service_file}")
        
        # 重新加载 systemd 用户配置
        result = subprocess.run(
            ['systemctl', '--user', 'daemon-reload'],
            capture_output=True, text=True, timeout=10
        )
        
        if result.returncode != 0:
            logger.error(f"重新加载 systemd 配置失败: {result.stderr}")
            return False
        
        logger.info("systemd 用户配置已重新加载")
        
        # 启用用户服务
        services_to_enable = ['ai-nas-upgrade.service', 'ai-nas.service']
        for service in services_to_enable:
            result = subprocess.run(
                ['systemctl', '--user', 'enable', service],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode != 0:
                logger.error(f"启用用户服务 {service} 失败: {result.stderr}")
                return False
            
            logger.info(f"用户服务 {service} 已启用")
        
        # 注意：不在这里启动服务，因为：
        # 1. 如果当前进程是通过 systemctl 启动的，再次启动会导致冲突
        # 2. 如果当前进程是手动启动的，启动服务会启动另一个进程，造成资源浪费
        # 3. 服务文件已注册，用户可以根据需要使用 systemctl 启动
        # 服务文件已注册成功
        logger.info("✅ 用户服务文件已注册成功")
        print("✅ AI-NAS 服务已注册为用户服务")
        print("📋 服务管理命令:")
        print("   升级服务:")
        print("     查看状态: systemctl --user status ai-nas-upgrade.service")
        print("     启动服务: systemctl --user start ai-nas-upgrade.service")
        print("     停止服务: systemctl --user stop ai-nas-upgrade.service")
        print("     重启服务: systemctl --user restart ai-nas-upgrade.service")
        print("   主服务:")
        print("     查看状态: systemctl --user status ai-nas.service")
        print("     启动服务: systemctl --user start ai-nas.service")
        print("     停止服务: systemctl --user stop ai-nas.service")
        print("     重启服务: systemctl --user restart ai-nas.service")
        return True
            
    except subprocess.TimeoutExpired:
        logger.error("systemctl 命令执行超时")
        return False
    except Exception as e:
        logger.error(f"注册用户服务时出错: {e}")
        return False

def start_upgrade_server(download_dir: str = None):
    """启动升级服务器（兼容模式）"""
    setup_logging()
    logger = logging.getLogger("main")
    
    # 确保config目录下的服务文件存在（自动生成）
    try:
        upgrade_config_obj = UpgradeConfig()
        config_dir = upgrade_config_obj.ai_nas_control_root / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        
        upgrade_service_file = config_dir / "ai-nas-upgrade.service"
        main_service_file = config_dir / "ai-nas.service"
        
        if not upgrade_service_file.exists():
            logger.info("自动生成升级服务文件...")
            upgrade_service_content = generate_service_file_content('upgrade', upgrade_config_obj)
            with open(upgrade_service_file, 'w', encoding='utf-8') as f:
                f.write(upgrade_service_content)
            logger.info(f"✅ 升级服务文件已生成: {upgrade_service_file}")
        
        if not main_service_file.exists():
            logger.info("自动生成主服务文件...")
            main_service_content = generate_service_file_content('main', upgrade_config_obj)
            with open(main_service_file, 'w', encoding='utf-8') as f:
                f.write(main_service_content)
            logger.info(f"✅ 主服务文件已生成: {main_service_file}")
    except Exception as e:
        logger.warning(f"自动生成服务文件时出错: {e}，将跳过此步骤")
    
    # 导入升级UI模块
    from ai_nas_control.modules.upgrade.ui.web_ui import UpgradeServerThread, UpgradeUIConfig, wait_for_server, check_port_available
    
    ui_config = UpgradeUIConfig()
    
    # 如果指定了下载目录，更新配置
    if download_dir:
        try:
            upgrade_config_obj = UpgradeConfig()
            upgrade_config_obj.download_dir = Path(download_dir)
            logger.info(f"设置下载目录: {download_dir}")
        except Exception as e:
            logger.warning(f"设置下载目录失败: {e}")
    
    logger.info("=" * 60)
    logger.info("AI-NAS Upgrade Server Starting...")
    logger.info("=" * 60)
    
    # 检查端口是否可用
    if not check_port_available(ui_config.SERVER_HOST, ui_config.SERVER_PORT):
        logger.error(f"端口 {ui_config.SERVER_PORT} 已被占用，请稍后再试")
        return 1
    
    # 启动服务器线程
    server_thread = UpgradeServerThread(ui_config.SERVER_HOST, ui_config.SERVER_PORT)
    server_thread.start()
    
    # 等待服务器启动
    if wait_for_server(ui_config.SERVER_HOST, ui_config.SERVER_PORT, ui_config.STARTUP_TIMEOUT):
        server_url = f"http://{ui_config.SERVER_HOST}:{ui_config.SERVER_PORT}"
        logger.info(f"升级服务器已启动: {server_url}")
        print(f"升级服务器运行在: {server_url}")
        
        # 在后台异步注册用户服务，避免阻塞主线程
        import threading
        def register_service_async():
            """异步注册用户服务"""
            try:
                logger.info("正在注册用户服务（后台）...")
                if register_user_service():
                    logger.info("✅ 用户服务已自动注册并启动（后台完成）")
                    print("✅ 用户服务已自动注册并启动")
                    print("📋 服务管理命令:")
                    print("   查看状态: systemctl --user status ai-nas-upgrade.service")
                    print("   停止服务: systemctl --user stop ai-nas-upgrade.service")
                    print("   重启服务: systemctl --user restart ai-nas-upgrade.service")
                    print("   禁用服务: systemctl --user disable ai-nas-upgrade.service")
                else:
                    logger.warning("⚠️ 用户服务注册失败，但服务器仍在运行")
                    print("⚠️ 用户服务注册失败，但服务器仍在运行")
            except Exception as e:
                logger.error(f"后台注册用户服务时出错: {e}")
        
        # 在后台线程中执行注册，不阻塞主线程
        service_thread = threading.Thread(target=register_service_async, daemon=True, name="Service-Register")
        service_thread.start()
        
        print("按 Ctrl+C 停止服务器")
        
        try:
            # 保持服务器运行
            while server_thread.is_alive():
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("正在停止服务器...")
            print("\n正在停止服务器...")
            return 0
    else:
        logger.error("服务器启动失败")
        return 1

def start_monitor_server():
    """启动监控服务器"""
    setup_logging()
    logger = logging.getLogger("main")
    
    # 配置参数
    host = monitor_config.monitor_service_host
    port = monitor_config.monitor_service_port
    
    logger.info("=" * 60)
    logger.info("AI-NAS Monitor Server Starting...")
    logger.info("=" * 60)
    
    # 检查端口是否可用
    if not check_port_available(host, port):
        logger.error(f"端口 {port} 已被占用，请稍后再试")
        return 1
    
    # 启动服务器线程
    server_thread = MonitorServerThread(host, port)
    server_thread.start()
    
    # 等待服务器启动
    if wait_for_server(host, port, 30):
        server_url = f"http://{host}:{port}"
        logger.info(f"监控服务器已启动: {server_url}")
        print(f"监控服务器运行在: {server_url}")
        print("监控Web界面: dashboard.html")
        print("按 Ctrl+C 停止服务器")
        
        try:
            # 保持服务器运行
            while server_thread.is_alive():
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("正在停止服务器...")
            print("\n正在停止服务器...")
            # 停止监控服务器
            if server_thread.server:
                server_thread.server.stop()
            return 0
    else:
        logger.error("服务器启动失败")
        return 1

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AI-NAS 控制中心")
    parser.add_argument("--control", action="store_true", help="启动控制中心")
    parser.add_argument("--upgrade", action="store_true", help="启动升级服务器")
    parser.add_argument("--monitor", action="store_true", help="启动监控服务器")
    parser.add_argument("--server", action="store_true", help="启动服务器模式")
    parser.add_argument("--download-dir", type=str, help="设置下载目录")
    parser.add_argument("--check", action="store_true", help="检查更新")
    parser.add_argument("--version", action="store_true", help="显示版本信息")
    parser.add_argument("--register-service", action="store_true", help="注册用户服务")
    
    args = parser.parse_args()
    
    if args.version:
        print("AI-NAS Control Center v1.0.0")
        return 0
    
    if args.register_service:
        # 注册用户服务
        setup_logging()
        logger = logging.getLogger("main")
        
        logger.info("=" * 60)
        logger.info("AI-NAS Upgrade Service Registration...")
        logger.info("=" * 60)
        
        if register_user_service():
            print("\n🎉 用户服务注册完成!")
            print("📝 服务将在用户登录时自动启动")
            print("🔧 如需修改服务配置，请编辑:")
            print(f"   {Path.home() / '.config' / 'systemd' / 'user' / 'ai-nas-upgrade.service'}")
            return 0
        else:
            print("\n❌ 用户服务注册失败")
            print("💡 请检查 systemctl 是否可用，或查看日志了解详细错误信息")
            return 1
    
    if args.check:
        # 命令行模式检查更新
        async def check_updates():
            manager = UpgradeManager()
            result = await manager.check_updates()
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
    
    if args.control:
        # 启动控制中心
        return start_control_server(args.download_dir)
    
    if args.monitor:
        # 启动监控服务器
        return start_monitor_server()
    
    if args.upgrade or args.server:
        # 启动升级服务器（兼容模式）
        return start_upgrade_server(args.download_dir)
    
    # 默认启动控制中心
    return start_control_server(args.download_dir)

if __name__ == '__main__':
    sys.exit(main())