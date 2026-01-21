"""
AI-NAS 升级模块配置
MVP版本 - 简化配置管理
"""

import os
import yaml
import configparser
from pathlib import Path
from typing import Dict, Any

class UpgradeConfig:
    """升级配置管理"""
    
    def __init__(self):
        # 加载配置文件
        self.config_file = Path(__file__).parent.parent.parent.parent.parent / "config" / "upgrade.conf"
        self._load_config()
        
        # 基础配置
        self.app_name = "ai-nas"
        self.current_version = self._get_current_version()
        
        # 协议选择配置（true=使用HTTP, false=使用FTP）
        use_http_str = self.get('USE_HTTP', 'false').lower()
        self.use_http = use_http_str in ('true', '1', 'yes', 'on')
        
        # HTTP服务器配置（如果使用HTTP）
        if self.use_http:
            http_host = self.get('HTTP_HOST')
            http_port = self.get('HTTP_PORT')
            if not http_host or not http_port:
                raise ValueError("HTTP服务器配置缺失：请在配置文件中设置 HTTP_HOST 和 HTTP_PORT")
            self.http_host = http_host
            self.http_port = int(http_port)
            self.http_path = self.get('HTTP_PATH', '/').strip('/')
        
        # FTP服务器配置（必须从配置文件读取，无默认值，作为备用）
        ftp_host = self.get('FTP_HOST')
        ftp_port = self.get('FTP_PORT')
        if not ftp_host or not ftp_port:
            raise ValueError("FTP服务器配置缺失：请在配置文件中设置 FTP_HOST 和 FTP_PORT")
        
        self.ftp_host = ftp_host
        self.ftp_port = int(ftp_port)
        self.ftp_path = self.get('FTP_PATH', '/')
        # FTP认证配置（可选，用于外网FTP服务器）
        self.ftp_username = self.get('FTP_USERNAME', '')  # 留空表示匿名FTP
        self.ftp_password = self.get('FTP_PASSWORD', '')  # 留空表示匿名FTP
        
        # 本地路径配置 - 使用相对路径避免硬编码
        # ai-nas-control 在项目根目录下，所以需要向上一级
        project_root = Path(__file__).parent.parent.parent.parent.parent.parent  # AI-NAS 项目根目录
        default_ai_nas_root = project_root / "ai_nas"
        default_ai_nas_control_root = Path(__file__).parent.parent.parent.parent.parent  # ai-nas-control根目录
        default_backup_dir = project_root / "backups"
        default_download_dir = project_root / "downloads"
        default_temp_dir = project_root / "temp"
        
        self.ai_nas_root = Path(self.get('AI_NAS_ROOT', str(default_ai_nas_root)))  # ai-nas根目录
        self.ai_nas_control_root = Path(self.get('AI_NAS_CONTROL_ROOT', str(default_ai_nas_control_root)))  # ai-nas-control根目录
        self.backup_dir = Path(self.get('BACKUP_DIR', str(default_backup_dir)))
        self.download_dir = Path(self.get('DOWNLOAD_DIR', str(default_download_dir)))  # 用户下载目录
        self.temp_dir = Path(self.get('TEMP_DIR', str(default_temp_dir)))
        
        # 部署配置 - 系统路径和命令
        import sys
        import shutil
        default_python = sys.executable  # 使用当前运行的Python解释器
        default_bash = shutil.which('bash') or '/bin/bash'
        
        self.python_executable = self.get('PYTHON_EXECUTABLE', default_python)
        self.bash_executable = self.get('BASH_EXECUTABLE', default_bash)
        self.ai_nas_start_script = self.get('AI_NAS_START_SCRIPT', 'quick_start.sh')
        
        # 进程配置
        self.main_process_name = "ai-nas"
        self.desktop_process_name = "desktop_app.py"
        
        # 升级服务配置（从环境变量或配置文件读取，有默认值）
        self.upgrade_service_port = int(os.getenv('UPGRADE_SERVICE_PORT', 
                                                  self.get('UPGRADE_SERVICE_PORT', '8002')))
        self.upgrade_service_host = os.getenv('UPGRADE_SERVICE_HOST', 
                                             self.get('UPGRADE_SERVICE_HOST', '0.0.0.0'))
        
        # 本地数据保护配置
        self._init_local_data_protection()
        
        # 确保目录存在
        self._ensure_directories()
    
    def _init_local_data_protection(self):
        """初始化本地数据保护配置"""
        # 受保护的目录（升级时不应该被覆盖）
        protected_dirs_str = self.get('PROTECTED_DIRECTORIES', 
            'data,venv,logs,uploads,processed,markdown,__pycache__,.git')
        self.protected_directories = [d.strip() for d in protected_dirs_str.split(',') if d.strip()]
        
        # 需要智能合并的文件（保留用户配置的关键部分）
        merge_files_str = self.get('MERGE_CONFIG_FILES', 'config.yaml')
        self.merge_config_files = [f.strip() for f in merge_files_str.split(',') if f.strip()]
        
        # 需要完全保留的文件（不覆盖）
        preserve_files_str = self.get('PRESERVE_FILES', '.env,alembic.ini,desktop_app.log')
        self.preserve_files = [f.strip() for f in preserve_files_str.split(',') if f.strip()]
        
        # 需要保护的配置文件键（智能合并时需要保留）
        protected_config_keys_str = self.get('PROTECTED_CONFIG_KEYS',
            'database,redis,ai.llm.api_key,ai.vlm.api_key,app.secret_key,paths,storage')
        self.protected_config_keys = [k.strip() for k in protected_config_keys_str.split(',') if k.strip()]
        
        # 需要完全排除的文件模式（升级包中不应包含）
        exclude_patterns_str = self.get('EXCLUDE_PATTERNS', 
            '*.pyc,*.log,*.backup,*.tmp,*.sqlite,*.db,.env*')
        self.exclude_patterns = [p.strip() for p in exclude_patterns_str.split(',') if p.strip()]
    
    def _load_config(self):
        """加载配置文件"""
        self.config = configparser.ConfigParser()
        
        if self.config_file.exists():
            try:
                self.config.read(self.config_file, encoding='utf-8')
                print(f"已加载配置文件: {self.config_file}")
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                self.config = configparser.ConfigParser()
        else:
            print(f"配置文件不存在，使用默认配置: {self.config_file}")
            self.config = configparser.ConfigParser()
    
    def get(self, key: str, default: str = None) -> str:
        """获取配置值"""
        try:
            # 尝试从DEFAULT section获取
            return self.config.get('DEFAULT', key, fallback=default)
        except:
            return default
    
    def _get_current_version(self) -> str:
        """获取当前版本"""
        try:
            # 从ai-nas的app/__init__.py读取版本
            # 先尝试从配置读取，如果没有则使用计算出的默认路径
            project_root = Path(__file__).parent.parent.parent.parent.parent.parent
            default_ai_nas_root = project_root / "ai_nas"
            ai_nas_root = Path(self.get('AI_NAS_ROOT', str(default_ai_nas_root)))
            init_file = ai_nas_root / "app" / "__init__.py"
            if init_file.exists():
                with open(init_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 查找 __version__ = "x.x.x" 模式
                    import re
                    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
                    if match:
                        return match.group(1)
            
            # 如果无法从__init__.py读取，尝试从config.yaml读取（向后兼容）
            config_file = ai_nas_root / "config.yaml"
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                    return config_data.get('app', {}).get('version', '5.5.1')
        except Exception as e:
            print(f"读取版本信息失败: {e}")
        return "5.5.1"
    
    def _ensure_directories(self):
        """确保必要目录存在"""
        for dir_path in [self.backup_dir, self.download_dir, self.temp_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def get_backup_path(self, version: str) -> Path:
        """获取备份路径"""
        return self.backup_dir / f"{self.app_name}-{version}"
    
    def get_download_path(self, version: str) -> Path:
        """获取下载路径"""
        return self.download_dir / f"{self.app_name}-{version}.tar.gz"
    
    def get_version_check_url(self) -> str:
        """获取版本检查URL（versions.json）"""
        if self.use_http:
            path = self.http_path.strip('/')
            if path:
                return f"http://{self.http_host}:{self.http_port}/{path}/versions.json"
            else:
                return f"http://{self.http_host}:{self.http_port}/versions.json"
        else:
            # FTP 方式不需要单独的版本检查URL，通过文件列表检查
            return f"ftp://{self.ftp_host}:{self.ftp_port}/"
    
    def get_download_url(self, version: str) -> str:
        """获取下载URL"""
        if self.use_http:
            # HTTP 方式：从 versions.json 中获取完整 URL，这里返回模板URL
            # 实际URL应该从 versions.json 中读取
            path = self.http_path.strip('/')
            if path:
                return f"http://{self.http_host}:{self.http_port}/{path}/ai_nas_v{version}.zip"
            else:
                return f"http://{self.http_host}:{self.http_port}/ai_nas_v{version}.zip"
        else:
            # FTP 方式
            path = self.ftp_path.strip('./').strip('/')
            if path == '':
                return f"ftp://{self.ftp_host}:{self.ftp_port}/ai_nas_v{version}.zip"
            else:
                return f"ftp://{self.ftp_host}:{self.ftp_port}/{path}/ai_nas_v{version}.zip"
    
    def get_upgrade_service_url(self) -> str:
        """获取升级服务URL"""
        return f"http://{self.upgrade_service_host}:{self.upgrade_service_port}"

# 全局配置实例
config = UpgradeConfig()
