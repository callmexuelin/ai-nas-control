"""
CPU资源数据收集器
"""

import psutil
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class CPUCollector(BaseCollector):
    """CPU资源收集器"""
    
    def __init__(self):
        super().__init__(
            name="cpu",
            description="CPU使用率和性能指标收集器"
        )
        self._cpu_count = psutil.cpu_count()
        self._cpu_freq = psutil.cpu_freq()
    
    def collect(self) -> Dict[str, Any]:
        """收集CPU数据"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_per_core = psutil.cpu_percent(interval=1, percpu=True)
            
            # CPU频率
            cpu_freq = psutil.cpu_freq()
            
            # CPU负载（Linux）
            load_avg = None
            try:
                load_avg = psutil.getloadavg()
            except AttributeError:
                # Windows不支持getloadavg
                pass
            
            # CPU时间统计
            cpu_times = psutil.cpu_times()
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'cpu_count': self._cpu_count,
                'cpu_percent': round(cpu_percent, 2),
                'cpu_per_core': [round(x, 2) for x in cpu_per_core],
                'cpu_freq': {
                    'current': round(cpu_freq.current, 2) if cpu_freq else None,
                    'min': round(cpu_freq.min, 2) if cpu_freq else None,
                    'max': round(cpu_freq.max, 2) if cpu_freq else None,
                },
                'load_avg': {
                    '1min': round(load_avg[0], 2) if load_avg else None,
                    '5min': round(load_avg[1], 2) if load_avg else None,
                    '15min': round(load_avg[2], 2) if load_avg else None,
                },
                'cpu_times': {
                    'user': round(cpu_times.user, 2),
                    'system': round(cpu_times.system, 2),
                    'idle': round(cpu_times.idle, 2),
                    'iowait': round(getattr(cpu_times, 'iowait', 0), 2),
                    'irq': round(getattr(cpu_times, 'irq', 0), 2),
                    'softirq': round(getattr(cpu_times, 'softirq', 0), 2),
                }
            }
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
            }
    
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        return [
            'cpu_count',
            'cpu_percent',
            'cpu_per_core',
            'cpu_freq.current',
            'cpu_freq.min',
            'cpu_freq.max',
            'load_avg.1min',
            'load_avg.5min',
            'load_avg.15min',
            'cpu_times.user',
            'cpu_times.system',
            'cpu_times.idle',
            'cpu_times.iowait',
            'cpu_times.irq',
            'cpu_times.softirq',
        ]
