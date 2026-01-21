"""
AI-NAS Control Center
统一管理系统各个功能模块
"""

__version__ = "1.0.0"
__author__ = "AI-NAS Team"
__email__ = "team@ai-nas.com"
__description__ = "AI-NAS Control Center - Unified system management platform"

from .core.control_manager import ControlManager
from .api.server import ControlAPIServer

__all__ = [
    "ControlManager",
    "ControlAPIServer",
]