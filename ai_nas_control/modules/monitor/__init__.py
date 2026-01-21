"""
AI-NAS 资源监控模块
提供系统硬件资源监控功能
"""

__version__ = "1.0.0"
__author__ = "AI-NAS Team"

from .core.monitor_manager import MonitorManager
from .core.config import MonitorConfig

__all__ = [
    "MonitorManager",
    "MonitorConfig",
]
