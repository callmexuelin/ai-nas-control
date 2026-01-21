"""
备份调度器
提供定时备份功能
"""

import threading
import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .backup_manager import BackupManager

# 中国时区（Asia/Shanghai, UTC+8）
CHINA_TZ = ZoneInfo('Asia/Shanghai')

class BackupScheduler:
    """备份调度器"""
    
    def __init__(self, backup_manager: BackupManager = None):
        self.backup_manager = backup_manager or BackupManager()
        self.scheduler_thread = None
        self.is_running = False
        self.config = None
        self.logger = logging.getLogger("backup_scheduler")
    
    def start_scheduled_backup(
        self,
        interval_hours: int = 24,
        backup_time: Optional[str] = None,  # "02:00" 格式
        include_core_db: bool = True,
        include_app_db: bool = True,
        include_data: bool = True,
        compress: bool = True
    ):
        """
        启动定时备份
        
        Args:
            interval_hours: 备份间隔（小时），默认24小时
            backup_time: 备份时间（HH:MM格式），例如 "02:00" 表示每天凌晨2点
            include_core_db: 是否备份核心数据库
            include_app_db: 是否备份应用数据库
            include_data: 是否备份数据文件
            compress: 是否压缩备份
        """
        if self.is_running:
            self.logger.warning("备份调度器已在运行")
            return False
        
        self.config = {
            'interval_hours': interval_hours,
            'backup_time': backup_time,
            'include_core_db': include_core_db,
            'include_app_db': include_app_db,
            'include_data': include_data,
            'compress': compress
        }
        
        self.is_running = True
        self.scheduler_thread = threading.Thread(
            target=self._run_scheduler,
            daemon=True,
            name="Backup-Scheduler"
        )
        self.scheduler_thread.start()
        self.logger.info("备份调度器已启动")
        return True
    
    def stop_scheduled_backup(self):
        """停止定时备份"""
        if not self.is_running:
            return False
        
        self.is_running = False
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        self.logger.info("备份调度器已停止")
        return True
    
    def _run_scheduler(self):
        """运行调度器"""
        self.logger.info("备份调度器开始运行")
        
        while self.is_running:
            try:
                # 计算下次备份时间
                next_backup_time = self._get_next_backup_time()
                # 获取当前中国时间（naive datetime用于计算）
                now_china = datetime.now(CHINA_TZ).replace(tzinfo=None)
                wait_seconds = (next_backup_time - now_china).total_seconds()
                
                if wait_seconds > 0:
                    self.logger.info(f"下次备份时间（中国时间）: {next_backup_time.strftime('%Y-%m-%d %H:%M:%S')} CST")
                    self.logger.info(f"等待时间: {wait_seconds / 3600:.1f} 小时")
                    
                    # 等待到备份时间
                    while self.is_running and wait_seconds > 0:
                        sleep_time = min(wait_seconds, 60)  # 每分钟检查一次
                        time.sleep(sleep_time)
                        wait_seconds -= sleep_time
                
                if not self.is_running:
                    break
                
                # 执行备份
                self.logger.info("开始执行定时备份...")
                result = self.backup_manager.create_backup(
                    backup_name=None,  # 使用默认时间戳命名
                    include_core_db=self.config['include_core_db'],
                    include_app_db=self.config['include_app_db'],
                    include_data=self.config['include_data'],
                    compress=self.config['compress']
                )
                
                if result['success']:
                    self.logger.info(f"定时备份成功: {result.get('backup_path')}")
                else:
                    self.logger.error(f"定时备份失败: {result.get('error')}")
                
                # 如果是间隔模式，等待指定间隔
                if self.config['backup_time'] is None:
                    wait_seconds = self.config['interval_hours'] * 3600
                    self.logger.info(f"等待 {self.config['interval_hours']} 小时后执行下一次备份...")
                    while self.is_running and wait_seconds > 0:
                        sleep_time = min(wait_seconds, 60)
                        time.sleep(sleep_time)
                        wait_seconds -= sleep_time
                
            except Exception as e:
                self.logger.error(f"备份调度器运行错误: {e}", exc_info=True)
                # 发生错误时等待1小时后重试
                time.sleep(3600)
        
        self.logger.info("备份调度器已停止")
    
    def _get_next_backup_time(self) -> datetime:
        """获取下次备份时间（使用中国时区）"""
        # 获取当前中国时间
        now_china = datetime.now(CHINA_TZ)
        now_naive = now_china.replace(tzinfo=None)
        
        if self.config['backup_time']:
            # 指定时间模式（例如每天02:00，使用中国时间）
            hour, minute = map(int, self.config['backup_time'].split(':'))
            next_backup = now_naive.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            # 如果今天的时间已过，则设置为明天
            if next_backup <= now_naive:
                next_backup += timedelta(days=1)
            
            return next_backup
        else:
            # 间隔模式（从当前时间开始计算）
            return now_naive + timedelta(hours=self.config['interval_hours'])
    
    def get_status(self) -> Dict[str, Any]:
        """获取调度器状态"""
        next_backup = None
        if self.is_running:
            next_backup_time = self._get_next_backup_time()
            # 添加时区信息（中国时间）
            next_backup_china = next_backup_time.replace(tzinfo=CHINA_TZ)
            next_backup = next_backup_china.isoformat()
        
        return {
            'is_running': self.is_running,
            'config': self.config,
            'next_backup_time': next_backup,
            'timezone': 'Asia/Shanghai (CST, UTC+8)'
        }

