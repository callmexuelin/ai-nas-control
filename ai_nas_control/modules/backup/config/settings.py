"""
备份模块配置
从配置文件中读取数据库和路径信息
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any

class BackupConfig:
    """备份配置管理"""
    
    def __init__(self):
        # 加载ai-nas的配置文件
        # __file__ 路径: ai-nas-control/ai_nas_control/modules/backup/config/settings.py
        # 需要找到项目根目录: /home/ai-nas/AI-NAS/
        # 从 upgrade.conf 配置文件中读取 AI_NAS_ROOT
        control_config_file = Path(__file__).parent.parent.parent.parent.parent / "config" / "upgrade.conf"
        
        # 先读取控制中心配置获取ai_nas根目录
        if control_config_file.exists():
            import configparser
            config = configparser.ConfigParser()
            config.read(control_config_file, encoding='utf-8')
            ai_nas_root_str = config.get('DEFAULT', 'AI_NAS_ROOT', fallback=None)
            if ai_nas_root_str:
                self.config_file = Path(ai_nas_root_str) / "config.yaml"
            else:
                # 默认路径
                project_root = Path(__file__).parent.parent.parent.parent.parent.parent.parent
                self.config_file = project_root / "ai_nas" / "config.yaml"
        else:
            # 默认路径
            project_root = Path(__file__).parent.parent.parent.parent.parent.parent.parent
            self.config_file = project_root / "ai_nas" / "config.yaml"
        
        # 加载配置
        self._load_config()
        
        # 从ai-nas-control的配置文件中读取备份目录
        control_config_file = Path(__file__).parent.parent.parent.parent.parent / "config" / "upgrade.conf"
        self._load_control_config(control_config_file)
        
        # 确保备份目录存在
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self):
        """加载ai-nas配置文件"""
        if not self.config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_file}")
        
        with open(self.config_file, 'r', encoding='utf-8') as f:
            self.config_data = yaml.safe_load(f) or {}
        
        # 数据库配置
        database_config = self.config_data.get('database', {})
        app_database_config = self.config_data.get('app_database', {})
        storage_config = self.config_data.get('storage', {})
        
        # 核心数据库配置（ai_nas）
        self.core_db_host = database_config.get('host', 'localhost')
        self.core_db_port = int(database_config.get('port', 5432))
        self.core_db_name = database_config.get('name', 'ai_nas')
        self.core_db_user = database_config.get('user', 'ai_nas_user')
        self.core_db_password = database_config.get('password', 'ai_nas_password')
        
        # 应用数据库配置（ai_nas_app）
        self.app_db_host = app_database_config.get('host', 'localhost')
        self.app_db_port = int(app_database_config.get('port', 5432))
        self.app_db_name = app_database_config.get('name', 'ai_nas_app')
        self.app_db_user = app_database_config.get('user', 'ai_nas_user')
        self.app_db_password = app_database_config.get('password', 'ai_nas_password')
        
        # 数据路径配置
        self.data_root = Path(storage_config.get('data_root', '/home/ai-nas/AI-NAS/ai_nas_data'))
        
        # AI-NAS根目录
        self.ai_nas_root = self.config_file.parent
    
    def _load_control_config(self, config_file: Path):
        """加载ai-nas-control配置文件"""
        if not config_file.exists():
            # 使用默认值
            project_root = Path(__file__).parent.parent.parent.parent.parent.parent.parent
            default_backup_dir = project_root / "backups"
            self.backup_dir = default_backup_dir
            return
        
        import configparser
        config = configparser.ConfigParser()
        config.read(config_file, encoding='utf-8')
        
        # 从配置文件中读取备份目录
        backup_dir_str = config.get('DEFAULT', 'BACKUP_DIR', fallback=None)
        if backup_dir_str:
            self.backup_dir = Path(backup_dir_str)
        else:
            # 使用默认值
            project_root = Path(__file__).parent.parent.parent.parent.parent.parent.parent
            default_backup_dir = project_root / "backups"
            self.backup_dir = default_backup_dir
    
    def get_core_db_config(self) -> Dict[str, Any]:
        """获取核心数据库配置"""
        return {
            'host': self.core_db_host,
            'port': self.core_db_port,
            'name': self.core_db_name,
            'user': self.core_db_user,
            'password': self.core_db_password
        }
    
    def get_app_db_config(self) -> Dict[str, Any]:
        """获取应用数据库配置"""
        return {
            'host': self.app_db_host,
            'port': self.app_db_port,
            'name': self.app_db_name,
            'user': self.app_db_user,
            'password': self.app_db_password
        }
    
    def get_data_paths(self) -> Dict[str, Path]:
        """获取数据路径"""
        return {
            'data_root': self.data_root,
            'ai_nas_root': self.ai_nas_root
        }

