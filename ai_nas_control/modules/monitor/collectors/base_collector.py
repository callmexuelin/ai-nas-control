"""
基础数据收集器接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from datetime import datetime

class BaseCollector(ABC):
    """数据收集器基类"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.enabled = True
        self.last_collection_time = None
        self.collection_count = 0
    
    @abstractmethod
    def collect(self) -> Dict[str, Any]:
        """收集数据，返回监控指标"""
        pass
    
    @abstractmethod
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        pass
    
    def is_enabled(self) -> bool:
        """检查收集器是否启用"""
        return self.enabled
    
    def enable(self):
        """启用收集器"""
        self.enabled = True
    
    def disable(self):
        """禁用收集器"""
        self.enabled = False
    
    def get_status(self) -> Dict[str, Any]:
        """获取收集器状态"""
        return {
            'name': self.name,
            'description': self.description,
            'enabled': self.enabled,
            'last_collection_time': self.last_collection_time,
            'collection_count': self.collection_count,
            'metrics': self.get_metrics()
        }
