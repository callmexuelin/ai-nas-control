"""
监控模块核心配置
"""

import os
from pathlib import Path
from typing import Dict, Any

class MonitorConfig:
    """监控模块配置管理"""
    
    def __init__(self):
        # 基础配置
        self.module_name = "monitor"
        self.module_version = "1.0.0"
        self.module_description = "AI-NAS 资源监控模块"
        
        # 监控服务配置（从环境变量读取，有默认值）
        self.monitor_service_port = int(os.getenv('MONITOR_PORT', '8004'))  # 监控服务端口
        self.monitor_service_host = os.getenv('MONITOR_HOST', '0.0.0.0')  # 允许外部访问
        
        # 数据收集配置
        self.collection_intervals = {
            'cpu': 5,        # CPU数据采集间隔（秒）
            'memory': 10,   # 内存数据采集间隔（秒）
            'disk': 30,     # 磁盘数据采集间隔（秒）
            'network': 60,  # 网络IP地址采集间隔（秒）
            'process': 60,  # 进程数据采集间隔（秒）
        }
        
        # 数据存储配置
        self.data_retention_hours = 24    # 实时数据保留时间（小时）
        self.data_retention_days = 30     # 历史数据保留时间（天）
        self.max_data_points = 1000       # 最大数据点数量
        
        # 监控阈值配置（基础版本，后续可扩展）
        self.thresholds = {
            'cpu_usage': 80,      # CPU使用率告警阈值
            'memory_usage': 85,   # 内存使用率告警阈值
            'disk_usage': 90,     # 磁盘使用率告警阈值
            'disk_temp': 60,      # 磁盘温度告警阈值
            'load_avg': 4.0,      # 系统负载告警阈值
        }
        
        # 存储路径配置
        self.data_dir = Path("/tmp/ai-nas-monitor")
        self.log_dir = Path("/tmp/ai-nas-monitor/logs")
        
        # 确保目录存在
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保必要目录存在"""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def get_collection_interval(self, metric_type: str) -> int:
        """获取指定指标类型的采集间隔"""
        return self.collection_intervals.get(metric_type, 30)
    
    def get_threshold(self, metric_name: str) -> float:
        """获取指定指标的告警阈值"""
        return self.thresholds.get(metric_name, 80.0)
    
    def get_monitor_service_url(self) -> str:
        """获取监控服务URL"""
        return f"http://{self.monitor_service_host}:{self.monitor_service_port}"

# 全局配置实例
config = MonitorConfig()
