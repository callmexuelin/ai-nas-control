"""
内存资源数据收集器
"""

import psutil
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class MemoryCollector(BaseCollector):
    """内存资源收集器"""
    
    def __init__(self):
        super().__init__(
            name="memory",
            description="内存使用情况收集器"
        )
    
    def collect(self) -> Dict[str, Any]:
        """收集内存数据"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # 虚拟内存
            virtual_memory = psutil.virtual_memory()
            
            # 交换内存
            swap_memory = psutil.swap_memory()
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'virtual_memory': {
                    'total_gb': round(virtual_memory.total / (1024**3), 2),
                    'available_gb': round(virtual_memory.available / (1024**3), 2),
                    'used_gb': round(virtual_memory.used / (1024**3), 2),
                    'free_gb': round(virtual_memory.free / (1024**3), 2),
                    'percent': round(virtual_memory.percent, 2),
                    'cached_gb': round(getattr(virtual_memory, 'cached', 0) / (1024**3), 2),
                    'buffers_gb': round(getattr(virtual_memory, 'buffers', 0) / (1024**3), 2),
                },
                'swap_memory': {
                    'total_gb': round(swap_memory.total / (1024**3), 2),
                    'used_gb': round(swap_memory.used / (1024**3), 2),
                    'free_gb': round(swap_memory.free / (1024**3), 2),
                    'percent': round(swap_memory.percent, 2),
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
            'virtual_memory.total_gb',
            'virtual_memory.available_gb',
            'virtual_memory.used_gb',
            'virtual_memory.free_gb',
            'virtual_memory.percent',
            'virtual_memory.cached_gb',
            'virtual_memory.buffers_gb',
            'swap_memory.total_gb',
            'swap_memory.used_gb',
            'swap_memory.free_gb',
            'swap_memory.percent',
        ]
