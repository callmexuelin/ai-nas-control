#!/usr/bin/env python3
"""
AI-NAS 控制管理器
统一管理系统各个模块
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass

from ..modules.upgrade.core.upgrade_manager import UpgradeManager
from ..modules.upgrade.config.settings import UpgradeConfig

@dataclass
class ModuleInfo:
    """模块信息"""
    name: str
    description: str
    enabled: bool
    manager: Any
    config: Any

class ControlManager:
    """AI-NAS 控制管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger("control_manager")
        self.modules: Dict[str, ModuleInfo] = {}
        self._initialize_modules()
    
    def _initialize_modules(self):
        """初始化所有模块"""
        # 初始化升级模块
        upgrade_config = UpgradeConfig()
        upgrade_manager = UpgradeManager()
        
        self.modules['upgrade'] = ModuleInfo(
            name='upgrade',
            description='系统升级管理',
            enabled=True,
            manager=upgrade_manager,
            config=upgrade_config
        )
        
        self.logger.info(f"已初始化 {len(self.modules)} 个模块")
    
    def get_module(self, module_name: str) -> Optional[ModuleInfo]:
        """获取指定模块"""
        return self.modules.get(module_name)
    
    def get_all_modules(self) -> Dict[str, ModuleInfo]:
        """获取所有模块"""
        return self.modules
    
    def get_enabled_modules(self) -> Dict[str, ModuleInfo]:
        """获取启用的模块"""
        return {name: module for name, module in self.modules.items() if module.enabled}
    
    async def get_system_status(self) -> Dict[str, Any]:
        """获取系统整体状态"""
        status = {
            'system': 'ai-nas-control',
            'version': '1.0.0',
            'modules': {},
            'overall_status': 'healthy'
        }
        
        # 获取各模块状态
        for name, module in self.modules.items():
            if module.enabled:
                try:
                    if hasattr(module.manager, 'get_status'):
                        module_status = module.manager.get_status()
                        status['modules'][name] = module_status
                    else:
                        status['modules'][name] = {'status': 'active'}
                except Exception as e:
                    self.logger.error(f"获取模块 {name} 状态失败: {e}")
                    status['modules'][name] = {'status': 'error', 'error': str(e)}
        
        return status
    
    async def execute_module_command(self, module_name: str, command: str, **kwargs) -> Dict[str, Any]:
        """执行模块命令"""
        module = self.get_module(module_name)
        if not module:
            return {'success': False, 'error': f'模块 {module_name} 不存在'}
        
        if not module.enabled:
            return {'success': False, 'error': f'模块 {module_name} 未启用'}
        
        try:
            # 根据命令类型执行相应操作
            if command == 'check_updates' and module_name == 'upgrade':
                result = await module.manager.check_updates()
                return result
            elif command == 'start_upgrade' and module_name == 'upgrade':
                target_version = kwargs.get('version')
                result = await module.manager.start_upgrade(target_version)
                return result
            elif command == 'get_status':
                result = module.manager.get_status()
                return result
            else:
                return {'success': False, 'error': f'未知命令: {command}'}
                
        except Exception as e:
            self.logger.error(f"执行模块 {module_name} 命令 {command} 失败: {e}")
            return {'success': False, 'error': str(e)}
    
    def enable_module(self, module_name: str) -> bool:
        """启用模块"""
        if module_name in self.modules:
            self.modules[module_name].enabled = True
            self.logger.info(f"模块 {module_name} 已启用")
            return True
        return False
    
    def disable_module(self, module_name: str) -> bool:
        """禁用模块"""
        if module_name in self.modules:
            self.modules[module_name].enabled = False
            self.logger.info(f"模块 {module_name} 已禁用")
            return True
        return False
