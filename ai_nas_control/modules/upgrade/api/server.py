"""
升级界面
MVP版本 - 独立的升级界面
"""

import webview
import threading
import uvicorn
import time
import socket
import sys
import os
import logging
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent

from ..core.upgrade_manager import UpgradeManager

class UpgradeUIConfig:
    """升级界面配置"""
    
    # 窗口配置
    WINDOW_TITLE = "AI-NAS 系统升级"
    WINDOW_WIDTH = 600
    WINDOW_HEIGHT = 500
    
    # 服务器配置（从环境变量读取，有默认值）
    SERVER_HOST = os.getenv('UPGRADE_SERVER_HOST', '0.0.0.0')  # 允许外部访问
    SERVER_PORT = int(os.getenv('UPGRADE_SERVER_PORT', '8002'))  # 升级服务端口
    
    # 启动超时配置（秒）
    STARTUP_TIMEOUT = 30
    STARTUP_CHECK_INTERVAL = 0.5

class UpgradeServerThread(threading.Thread):
    """升级服务器线程"""
    
    def __init__(self, host: str, port: int):
        super().__init__(daemon=True, name="Upgrade-Server")
        self.host = host
        self.port = port
        self.server = None
        self.is_ready = threading.Event()
        self.logger = logging.getLogger("upgrade_ui.server")
        # 延迟初始化UpgradeManager，避免在启动时阻塞
        self.upgrade_manager = None
        # 延迟初始化BackupManager，避免在启动时阻塞
        self.backup_manager = None
        # 延迟初始化BackupScheduler，避免在启动时阻塞
        self.backup_scheduler = None
        # 缓存HTML模板，避免每次请求都读取文件
        self._html_template = None
    
    def run(self):
        """运行服务器"""
        try:
            self.logger.info(f"Starting upgrade server on {self.host}:{self.port}")
            
            # 创建FastAPI应用
            from fastapi import FastAPI
            from fastapi.staticfiles import StaticFiles
            from fastapi.responses import HTMLResponse
            
            app = FastAPI(title="AI-NAS Upgrade Service")
            
            # 静态文件服务
            static_dir = Path(__file__).parent.parent / "ui" / "static"
            static_dir.mkdir(exist_ok=True)
            app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
            
            @app.get("/", response_class=HTMLResponse)
            async def get_upgrade_ui():
                """获取升级界面"""
                return self._get_upgrade_html()
            
            @app.get("/api/status")
            async def get_status():
                """获取升级状态"""
                if self.upgrade_manager is None:
                    self.upgrade_manager = UpgradeManager()
                return self.upgrade_manager.get_status()
            
            @app.post("/api/check-updates")
            async def check_updates():
                """检查更新"""
                if self.upgrade_manager is None:
                    self.upgrade_manager = UpgradeManager()
                result = await self.upgrade_manager.check_updates()
                return result
            
            @app.post("/api/start-upgrade")
            async def start_upgrade(request: dict = None):
                """开始升级"""
                # 从请求中获取目标版本，如果没有则使用最新版本
                target_version = None
                if request and 'version' in request:
                    target_version = request['version']
                else:
                    # 获取最新版本
                    from ..core.version_checker import VersionChecker
                    version_checker = VersionChecker()
                    update_info = version_checker.check_for_updates()
                    if update_info.get('has_update'):
                        target_version = update_info['latest_version']
                    else:
                        target_version = update_info['current_version']
                
                if not target_version:
                    return {"success": False, "error": "无法确定目标版本"}
                
                if self.upgrade_manager is None:
                    self.upgrade_manager = UpgradeManager()
                result = await self.upgrade_manager.start_upgrade(target_version)
                return result
            
            @app.get("/api/backups")
            async def get_backups():
                """获取备份列表（升级模块的版本备份）"""
                if self.upgrade_manager is None:
                    self.upgrade_manager = UpgradeManager()
                return self.upgrade_manager.get_available_backups()
            
            # 数据库备份模块API（新增）
            @app.post("/api/backup/create")
            async def create_backup(request: dict = None):
                """创建数据库备份"""
                try:
                    from ...backup.core.backup_manager import BackupManager
                    
                    if self.backup_manager is None:
                        self.backup_manager = BackupManager()
                    
                    backup_name = request.get('backup_name') if request else None
                    include_core_db = request.get('include_core_db', True) if request else True
                    include_app_db = request.get('include_app_db', True) if request else True
                    include_data = request.get('include_data', True) if request else True
                    compress = request.get('compress', True) if request else True
                    
                    result = self.backup_manager.create_backup(
                        backup_name=backup_name,
                        include_core_db=include_core_db,
                        include_app_db=include_app_db,
                        include_data=include_data,
                        compress=compress
                    )
                    return result
                except Exception as e:
                    self.logger.error(f"创建备份失败: {e}")
                    return {"success": False, "error": str(e), "message": f"创建备份失败: {str(e)}"}
            
            @app.get("/api/backup/list")
            async def list_database_backups():
                """列出所有数据库备份"""
                try:
                    from ...backup.core.backup_manager import BackupManager
                    
                    if self.backup_manager is None:
                        self.backup_manager = BackupManager()
                    
                    result = self.backup_manager.list_backups()
                    return result
                except Exception as e:
                    self.logger.error(f"列出备份失败: {e}")
                    return {"success": False, "error": str(e), "message": f"列出备份失败: {str(e)}"}
            
            @app.get("/api/backup/info/{backup_name}")
            async def get_backup_info(backup_name: str):
                """获取备份信息"""
                try:
                    from ...backup.core.backup_manager import BackupManager
                    
                    if self.backup_manager is None:
                        self.backup_manager = BackupManager()
                    
                    result = self.backup_manager.get_backup_info(backup_name)
                    return result
                except Exception as e:
                    self.logger.error(f"获取备份信息失败: {e}")
                    return {"success": False, "error": str(e), "message": f"获取备份信息失败: {str(e)}"}
            
            # 定时备份API
            @app.post("/api/backup/schedule/start")
            async def start_scheduled_backup(request: dict = None):
                """启动定时备份"""
                try:
                    from ...backup.core.backup_manager import BackupManager
                    from ...backup.core.scheduler import BackupScheduler
                    
                    if self.backup_manager is None:
                        self.backup_manager = BackupManager()
                    
                    if self.backup_scheduler is None:
                        self.backup_scheduler = BackupScheduler(self.backup_manager)
                    
                    interval_hours = request.get('interval_hours', 24) if request else 24
                    backup_time = request.get('backup_time', None) if request else None
                    include_core_db = request.get('include_core_db', True) if request else True
                    include_app_db = request.get('include_app_db', True) if request else True
                    include_data = request.get('include_data', True) if request else True
                    compress = request.get('compress', True) if request else True
                    
                    success = self.backup_scheduler.start_scheduled_backup(
                        interval_hours=interval_hours,
                        backup_time=backup_time,
                        include_core_db=include_core_db,
                        include_app_db=include_app_db,
                        include_data=include_data,
                        compress=compress
                    )
                    
                    if success:
                        status = self.backup_scheduler.get_status()
                        return {
                            'success': True,
                            'message': '定时备份已启动',
                            'status': status
                        }
                    else:
                        return {
                            'success': False,
                            'error': '定时备份启动失败',
                            'message': '定时备份已在运行或启动失败'
                        }
                except Exception as e:
                    self.logger.error(f"启动定时备份失败: {e}")
                    return {"success": False, "error": str(e), "message": f"启动定时备份失败: {str(e)}"}
            
            @app.post("/api/backup/schedule/stop")
            async def stop_scheduled_backup():
                """停止定时备份"""
                try:
                    if self.backup_scheduler is None:
                        return {"success": False, "error": "定时备份未启动", "message": "定时备份未启动"}
                    
                    success = self.backup_scheduler.stop_scheduled_backup()
                    if success:
                        return {
                            'success': True,
                            'message': '定时备份已停止'
                        }
                    else:
                        return {
                            'success': False,
                            'error': '定时备份停止失败',
                            'message': '定时备份未运行或停止失败'
                        }
                except Exception as e:
                    self.logger.error(f"停止定时备份失败: {e}")
                    return {"success": False, "error": str(e), "message": f"停止定时备份失败: {str(e)}"}
            
            @app.get("/api/backup/schedule/status")
            async def get_schedule_status():
                """获取定时备份状态"""
                try:
                    if self.backup_scheduler is None:
                        from ...backup.core.backup_manager import BackupManager
                        from ...backup.core.scheduler import BackupScheduler
                        
                        if self.backup_manager is None:
                            self.backup_manager = BackupManager()
                        
                        self.backup_scheduler = BackupScheduler(self.backup_manager)
                    
                    status = self.backup_scheduler.get_status()
                    return {
                        'success': True,
                        'status': status
                    }
                except Exception as e:
                    self.logger.error(f"获取定时备份状态失败: {e}")
                    return {"success": False, "error": str(e), "message": f"获取定时备份状态失败: {str(e)}"}
            
            @app.get("/api/system-info")
            async def get_system_info():
                """获取系统信息"""
                import psutil
                import time
                from datetime import datetime, timedelta
                
                try:
                    # 获取系统运行时间
                    boot_time = datetime.fromtimestamp(psutil.boot_time())
                    uptime = datetime.now() - boot_time
                    uptime_str = f"{uptime.days}天{uptime.seconds//3600}小时"
                    
                    # 获取服务状态（这里简化处理）
                    service_status = "正常"
                    
                    return {
                        "uptime": uptime_str,
                        "service_status": service_status,
                        "last_upgrade": "无记录",  # 可以从配置文件或数据库读取
                        "upgrade_count": 0  # 可以从配置文件或数据库读取
                    }
                except Exception as e:
                    return {
                        "uptime": "未知",
                        "service_status": "检查中",
                        "last_upgrade": "无记录",
                        "upgrade_count": 0,
                        "error": str(e)
                    }
            
            @app.get("/api/ai-nas-logs")
            async def get_ai_nas_logs():
                """获取AI-NAS系统日志"""
                try:
                    # AI-NAS日志文件路径 - 使用正确的日志文件名
                    log_file_path = Path(__file__).parent.parent.parent.parent.parent / "ai_nas" / "logs" / "ai_nas.log"
                    
                    if not log_file_path.exists():
                        # 如果主日志文件不存在，尝试其他日志文件
                        alternative_logs = [
                            "uploads.log",
                            "processing.log", 
                            "api.log"
                        ]
                        
                        for alt_log in alternative_logs:
                            alt_path = Path(__file__).parent.parent.parent.parent.parent / "ai_nas" / "logs" / alt_log
                            if alt_path.exists():
                                log_file_path = alt_path
                                break
                        
                        if not log_file_path.exists():
                            # 如果所有日志文件都不存在，尝试获取系统日志
                            try:
                                import subprocess
                                # 尝试获取AI-NAS相关的系统日志
                                # 从环境变量读取AI-NAS端口，默认8000
                                import os
                                ai_nas_port = os.getenv('AI_NAS_PORT', '8000')
                                result = subprocess.run([
                                    'journalctl', '--since', '1 hour ago', 
                                    f'--grep', f'ai-nas|AI-NAS|uvicorn.*{ai_nas_port}',
                                    '--no-pager', '-n', '50'
                                ], capture_output=True, text=True, timeout=5)
                                
                                if result.returncode == 0 and result.stdout.strip():
                                    # 解析系统日志
                                    system_logs = []
                                    for line in result.stdout.strip().split('\n'):
                                        if line.strip():
                                            # 解析journalctl格式的日志
                                            parts = line.split(' ', 4)
                                            if len(parts) >= 5:
                                                timestamp = f"{parts[0]} {parts[1]} {parts[2]}"
                                                level = "INFO"
                                                message = parts[4]
                                                
                                                # 确定日志级别
                                                if any(word in message.lower() for word in ['error', 'failed', 'exception']):
                                                    level = "ERROR"
                                                elif any(word in message.lower() for word in ['warning', 'warn']):
                                                    level = "WARNING"
                                                
                                                system_logs.append({
                                                    "timestamp": timestamp,
                                                    "level": level,
                                                    "message": message,
                                                    "type": level.lower()
                                                })
                                    
                                    if system_logs:
                                        return {
                                            "logs": system_logs,
                                            "note": "显示AI-NAS系统日志（最近1小时）"
                                        }
                            except Exception:
                                pass
                            
                            # 如果系统日志也获取失败，返回系统状态信息
                            from datetime import datetime
                            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            return {
                                "logs": [
                                    {
                                        "timestamp": current_time,
                                        "level": "INFO",
                                        "message": "AI-NAS日志文件不存在，显示系统状态信息",
                                        "type": "info"
                                    },
                                    {
                                        "timestamp": current_time,
                                        "level": "INFO", 
                                        "message": f"AI-NAS服务正在运行 (PID: {get_ai_nas_pid()})",
                                        "type": "info"
                                    },
                                    {
                                        "timestamp": current_time,
                                        "level": "INFO",
                                        "message": "升级界面已连接到AI-NAS系统",
                                        "type": "info"
                                    },
                                    {
                                        "timestamp": current_time,
                                        "level": "INFO",
                                        "message": "提示：AI-NAS日志配置可能需要调整",
                                        "type": "warning"
                                    }
                                ],
                                "note": "AI-NAS日志文件未找到，显示系统状态信息"
                            }
                    
                    # 读取最后200行日志，确保获取最新内容
                    # 使用二进制模式读取，避免编码问题
                    with open(log_file_path, 'rb') as f:
                        # 移动到文件末尾
                        f.seek(0, 2)  # 移动到文件末尾
                        file_size = f.tell()
                        
                        # 如果文件太大，只读取最后部分
                        if file_size > 1024 * 1024:  # 如果文件大于1MB
                            f.seek(max(0, file_size - 1024 * 1024))  # 读取最后1MB
                        
                        # 读取内容并解码
                        content = f.read().decode('utf-8', errors='ignore')
                        lines = content.splitlines()
                        
                        # 获取最后200行
                        recent_logs = lines[-200:] if len(lines) > 200 else lines
                        
                        # 处理日志格式
                        processed_logs = []
                        for line in recent_logs:
                            line = line.strip()
                            if line:
                                # 解析日志格式，提取时间戳和消息
                                if ' - ' in line:
                                    parts = line.split(' - ', 2)
                                    if len(parts) >= 3:
                                        timestamp = parts[0]
                                        level = parts[1]
                                        message = parts[2]
                                        
                                        # 确定日志类型
                                        log_type = 'info'
                                        if 'ERROR' in level:
                                            log_type = 'error'
                                        elif 'WARNING' in level or 'WARN' in level:
                                            log_type = 'warning'
                                        elif 'DEBUG' in level:
                                            log_type = 'info'
                                        
                                        processed_logs.append({
                                            "timestamp": timestamp,
                                            "level": level,
                                            "message": message,
                                            "type": log_type
                                        })
                                    else:
                                        processed_logs.append({
                                            "timestamp": "",
                                            "level": "INFO",
                                            "message": line,
                                            "type": "info"
                                        })
                                else:
                                    processed_logs.append({
                                        "timestamp": "",
                                        "level": "INFO", 
                                        "message": line,
                                        "type": "info"
                                    })
                        
                        return {
                            "logs": processed_logs,
                            "total_lines": len(lines),
                            "recent_lines": len(processed_logs)
                        }
                        
                except Exception as e:
                    from datetime import datetime
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    return {
                        "logs": [
                            {
                                "timestamp": current_time,
                                "level": "ERROR",
                                "message": f"读取日志失败: {str(e)}",
                                "type": "error"
                            }
                        ],
                        "error": str(e)
                    }
            
            def get_ai_nas_pid():
                """获取AI-NAS进程ID"""
                try:
                    import subprocess
                    import os
                    # 从环境变量读取AI-NAS端口，默认8000
                    ai_nas_port = os.getenv('AI_NAS_PORT', '8000')
                    result = subprocess.run(['pgrep', '-f', f'uvicorn.*{ai_nas_port}'], 
                                         capture_output=True, text=True)
                    if result.returncode == 0:
                        return result.stdout.strip().split('\n')[0]
                    return "未知"
                except:
                    return "未知"
            
            # 配置 uvicorn
            config = uvicorn.Config(
                app,
                host=self.host,
                port=self.port,
                log_level="info",
                access_log=True,
                loop="asyncio"
            )
            
            self.server = uvicorn.Server(config)
            
            # 标记服务器准备就绪
            self.is_ready.set()
            
            # 启动定时备份（如果配置启用）
            self._start_auto_backup_if_enabled()
            
            # 运行服务器（阻塞）
            self.server.run()
            
        except Exception as e:
            self.logger.error(f"Server failed to start: {e}")
            raise
    
    def _start_auto_backup_if_enabled(self):
        """如果配置启用，自动启动定时备份"""
        try:
            # 读取配置文件
            config_file = Path(__file__).parent.parent.parent.parent.parent / "config" / "upgrade.conf"
            if not config_file.exists():
                return
            
            import configparser
            config = configparser.ConfigParser()
            config.read(config_file, encoding='utf-8')
            
            # 检查是否启用定时备份
            auto_enabled_str = config.get('DEFAULT', 'BACKUP_AUTO_ENABLED', fallback='false').lower()
            if auto_enabled_str not in ('true', '1', 'yes', 'on'):
                self.logger.info("定时备份未启用（配置文件中 BACKUP_AUTO_ENABLED=false）")
                return
            
            # 获取备份配置
            backup_time = config.get('DEFAULT', 'BACKUP_TIME', fallback=None)
            if backup_time:
                backup_time = backup_time.strip() if backup_time.strip() else None
            
            try:
                interval_hours = int(config.get('DEFAULT', 'BACKUP_INTERVAL_HOURS', fallback='24'))
            except (ValueError, TypeError):
                interval_hours = 24
            
            include_core_db_str = config.get('DEFAULT', 'BACKUP_INCLUDE_CORE_DB', fallback='true').lower()
            include_core_db = include_core_db_str in ('true', '1', 'yes', 'on')
            
            include_app_db_str = config.get('DEFAULT', 'BACKUP_INCLUDE_APP_DB', fallback='true').lower()
            include_app_db = include_app_db_str in ('true', '1', 'yes', 'on')
            
            include_data_str = config.get('DEFAULT', 'BACKUP_INCLUDE_DATA', fallback='true').lower()
            include_data = include_data_str in ('true', '1', 'yes', 'on')
            
            compress_str = config.get('DEFAULT', 'BACKUP_COMPRESS', fallback='true').lower()
            compress = compress_str in ('true', '1', 'yes', 'on')
            
            # 初始化备份管理器和调度器
            from ...backup.core.backup_manager import BackupManager
            from ...backup.core.scheduler import BackupScheduler
            
            if self.backup_manager is None:
                self.backup_manager = BackupManager()
            
            if self.backup_scheduler is None:
                self.backup_scheduler = BackupScheduler(self.backup_manager)
            
            # 启动定时备份
            success = self.backup_scheduler.start_scheduled_backup(
                interval_hours=interval_hours,
                backup_time=backup_time,
                include_core_db=include_core_db,
                include_app_db=include_app_db,
                include_data=include_data,
                compress=compress
            )
            
            if success:
                status = self.backup_scheduler.get_status()
                if backup_time:
                    self.logger.info(f"✅ 定时备份已启动: 每天 {backup_time}")
                else:
                    self.logger.info(f"✅ 定时备份已启动: 每 {interval_hours} 小时")
                self.logger.info(f"下次备份时间: {status.get('next_backup_time')}")
            else:
                self.logger.warning("⚠️ 定时备份启动失败（可能已在运行）")
                
        except Exception as e:
            self.logger.warning(f"自动启动定时备份时出错: {e}，将跳过此步骤")
    
    def _get_upgrade_html(self) -> str:
        """获取升级界面HTML（使用缓存）"""
        # 如果已缓存，直接返回
        if self._html_template is not None:
            return self._html_template
        
        # 首次加载时读取文件
        template_path = Path(__file__).parent.parent / "ui" / "templates" / "upgrade.html"
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                self._html_template = f.read()
                return self._html_template
        except FileNotFoundError:
            # 如果模板文件不存在，返回简单的错误页面
            error_html = """
<!DOCTYPE html>
            <html>
            <head><title>升级界面</title></head>
<body>
                <h1>升级界面模板文件未找到</h1>
                <p>请确保 templates/upgrade.html 文件存在</p>
</body>
</html>
        """
            self._html_template = error_html
            return error_html

def check_port_available(host: str, port: int) -> bool:
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            return result != 0  # 端口可用返回 True
    except Exception:
        return False

def wait_for_server(host: str, port: int, timeout: float = 30) -> bool:
    """等待服务器启动"""
    logger = logging.getLogger("upgrade_ui.startup")
    start_time = time.time()
    
    logger.info(f"Waiting for upgrade server at {host}:{port}...")
    
    while time.time() - start_time < timeout:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                if sock.connect_ex((host, port)) == 0:
                    logger.info("Upgrade server is ready!")
                    return True
        except Exception:
            pass
        
        time.sleep(UpgradeUIConfig.STARTUP_CHECK_INTERVAL)
    
    logger.error(f"Upgrade server failed to start within {timeout} seconds")
    return False

def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('upgrade_ui.log', encoding='utf-8')
        ]
    )

def main():
    """主函数"""
    # 配置日志
    setup_logging()
    logger = logging.getLogger("upgrade_ui.main")
    
    logger.info("=" * 60)
    logger.info("AI-NAS Upgrade UI Starting...")
    logger.info("=" * 60)
    
    # 检查端口是否被占用
    if not check_port_available(
        UpgradeUIConfig.SERVER_HOST, 
        UpgradeUIConfig.SERVER_PORT
    ):
        logger.warning(
            f"Port {UpgradeUIConfig.SERVER_PORT} is already in use. "
            "Attempting to connect to existing server..."
        )
        server_url = f"http://{UpgradeUIConfig.SERVER_HOST}:{UpgradeUIConfig.SERVER_PORT}"
    else:
        # 启动后台服务器
        logger.info("Starting background upgrade server thread...")
        server_thread = UpgradeServerThread(
            UpgradeUIConfig.SERVER_HOST, 
            UpgradeUIConfig.SERVER_PORT
        )
        server_thread.start()
        
        # 等待服务器线程准备就绪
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
    
    # 创建升级界面窗口
    logger.info(f"Creating upgrade window at {server_url}")
    
    try:
        # 创建主窗口
        window = webview.create_window(
            title=UpgradeUIConfig.WINDOW_TITLE,
            url=server_url,
            width=UpgradeUIConfig.WINDOW_WIDTH,
            height=UpgradeUIConfig.WINDOW_HEIGHT,
            resizable=False,
            fullscreen=False,
            background_color='#FFFFFF',
            confirm_close=False
        )
        
        # 启动 WebView（阻塞直到窗口关闭）
        logger.info("Starting WebView window...")
        webview.start(debug=False, http_server=False)
        
        logger.info("Upgrade window closed by user")
        
    except Exception as e:
        logger.error(f"Failed to create upgrade window: {e}")
        sys.exit(1)
    
    logger.info("=" * 60)
    logger.info("AI-NAS Upgrade UI Stopped")
    logger.info("=" * 60)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n🛑 Upgrade UI interrupted by user")
        sys.exit(0)
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
