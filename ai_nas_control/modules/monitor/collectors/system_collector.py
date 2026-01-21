"""
系统资源数据收集器
"""

import psutil
import platform
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class SystemCollector(BaseCollector):
    """系统资源收集器"""
    
    def __init__(self):
        super().__init__(
            name="system",
            description="系统基础信息收集器"
        )
        self._boot_time = psutil.boot_time()
        self._platform_info = {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
        }
    
    def collect(self) -> Dict[str, Any]:
        """收集系统基础信息"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # 获取系统信息
            boot_time = datetime.fromtimestamp(self._boot_time)
            uptime = datetime.now() - boot_time
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'platform': self._platform_info,
                'boot_time': boot_time.isoformat(),
                'uptime_seconds': uptime.total_seconds(),
                'uptime_hours': uptime.total_seconds() / 3600,
                'uptime_days': uptime.days,
                'users': len(psutil.users()),
                'hostname': platform.node(),
            }
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'platform': self._platform_info,
            }
    
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        return [
            'platform.system',
            'platform.release', 
            'platform.version',
            'platform.machine',
            'platform.processor',
            'boot_time',
            'uptime_seconds',
            'uptime_hours',
            'uptime_days',
            'users',
            'hostname',
        ]
