"""
升级管理器
MVP版本 - 核心升级流程控制
"""

import asyncio
from typing import Dict, Any, Optional, Callable
from .version_checker import VersionChecker
from .downloader import Downloader
from .installer import Installer
from ..config.settings import config

class UpgradeManager:
    """升级管理器"""
    
    def __init__(self):
        self.version_checker = VersionChecker()
        self.downloader = Downloader()
        self.installer = Installer()
        self.current_status = "idle"
        self.progress_callback: Optional[Callable[[str, Dict[str, Any]], None]] = None
    
    def set_progress_callback(self, callback: Callable[[str, Dict[str, Any]], None]):
        """设置进度回调函数"""
        self.progress_callback = callback
    
    def _update_status(self, status: str, data: Dict[str, Any] = None):
        """更新状态"""
        self.current_status = status
        if self.progress_callback:
            self.progress_callback(status, data or {})
    
    async def check_updates(self) -> Dict[str, Any]:
        """
        检查更新
        
        Returns:
            检查结果
        """
        try:
            self._update_status("checking", {"message": "正在检查更新..."})
            
            result = self.version_checker.check_for_updates()
            
            if result.get('has_update'):
                self._update_status("update_available", {
                    "current_version": result['current_version'],
                    "latest_version": result['latest_version'],
                    "release_notes": result.get('release_notes', ''),
                    "file_size": result.get('file_size', 0)
                })
            else:
                self._update_status("no_update", {
                    "current_version": result['current_version'],
                    "message": "已是最新版本"
                })
            
            return result
            
        except Exception as e:
            self._update_status("error", {"error": str(e)})
            return {
                'success': False,
                'error': str(e),
                'message': f'检查更新失败: {str(e)}'
            }
    
    async def start_upgrade(self, target_version: str) -> Dict[str, Any]:
        """
        开始升级流程
        
        Args:
            target_version: 目标版本
            
        Returns:
            升级结果
        """
        try:
            self._update_status("starting", {"message": "开始升级流程..."})
            
            # 1. 检查更新信息，获取实际的下载URL
            self._update_status("checking", {"message": "正在检查更新信息..."})
            update_info = self.version_checker.check_for_updates()
            
            if not update_info.get('has_update'):
                error_msg = "没有可用的更新"
                print(f"❌ {error_msg}")
                self._update_status("error", {"error": error_msg})
                return {'success': False, 'error': error_msg}
            
            # 使用实际的下载URL和文件名
            download_url = update_info.get('download_url')
            if not download_url:
                error_msg = "无法获取下载URL"
                print(f"❌ {error_msg}")
                self._update_status("error", {"error": error_msg})
                return {'success': False, 'error': error_msg}
            
            # 从URL中提取文件名
            import os
            filename = os.path.basename(download_url)
            
            # 2. 下载升级包
            self._update_status("downloading", {"message": f"正在下载升级包 {target_version}..."})
            print(f"开始下载升级包: {target_version}")
            download_result = self.downloader.download_upgrade_package_from_url(download_url, filename)
            
            if not download_result['success']:
                error_msg = f"下载失败: {download_result.get('error', '未知错误')}"
                print(f"❌ {error_msg}")
                self._update_status("error", {"error": error_msg})
                return download_result
            
            print(f"✅ 下载完成: {download_result.get('file_path', '')}")
            
            # 2. 解压升级包
            self._update_status("extracting", {"message": "正在解压升级包..."})
            print(f"开始解压升级包: {download_result['file_path']}")
            extract_result = self.installer.extract_upgrade_package(
                download_result['file_path'],
                str(config.temp_dir)
            )
            
            if not extract_result['success']:
                error_msg = f"解压失败: {extract_result.get('error', '未知错误')}"
                print(f"❌ {error_msg}")
                self._update_status("error", {"error": error_msg})
                return extract_result
            
            print(f"✅ 解压完成: {extract_result.get('extract_dir', '')}")
            
            # 3. 安装新版本
            self._update_status("installing", {"message": "正在安装新版本..."})
            print("开始安装新版本...")
            install_result = self.installer.install_new_version(extract_result['extract_dir'])
            
            if not install_result['success']:
                error_msg = f"安装失败: {install_result.get('error', '未知错误')}"
                print(f"❌ {error_msg}")
                self._update_status("error", {"error": error_msg, "debug_info": error_msg})
                return install_result
            
            print("✅ 安装完成")
            self._update_status("installing", {"message": "安装完成，正在合并配置文件..."})
            
            # 4. 启动新版本
            self._update_status("starting_new", {"message": "正在启动新版本..."})
            print("开始启动新版本...")
            start_result = self.installer.start_ai_nas()
            
            if not start_result['success']:
                self._update_status("error", {"error": start_result['error']})
                return start_result
            
            # 5. 升级完成
            self._update_status("completed", {
                "message": "升级完成",
                "new_version": target_version
            })
            
            return {
                'success': True,
                'message': '升级完成',
                'new_version': target_version
            }
            
        except Exception as e:
            self._update_status("error", {"error": str(e)})
            return {
                'success': False,
                'error': str(e),
                'message': f'升级失败: {str(e)}'
            }
    
    async def rollback(self, version: str) -> Dict[str, Any]:
        """
        回滚到指定版本
        
        Args:
            version: 要回滚的版本
            
        Returns:
            回滚结果
        """
        try:
            self._update_status("rolling_back", {"message": f"正在回滚到版本 {version}..."})
            
            result = self.installer.rollback_to_backup(version)
            
            if result['success']:
                # 启动回滚后的版本
                start_result = self.installer.start_ai_nas()
                if start_result['success']:
                    self._update_status("rollback_completed", {
                        "message": f"已回滚到版本 {version}",
                        "version": version
                    })
                else:
                    self._update_status("error", {"error": "回滚后启动失败"})
                    return start_result
            else:
                self._update_status("error", {"error": result['error']})
            
            return result
            
        except Exception as e:
            self._update_status("error", {"error": str(e)})
            return {
                'success': False,
                'error': str(e),
                'message': f'回滚失败: {str(e)}'
            }
    
    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        # 动态读取当前版本，避免缓存问题
        try:
            import re
            from pathlib import Path
            ai_nas_root = Path(config.ai_nas_root)
            init_file = ai_nas_root / "app" / "__init__.py"
            if init_file.exists():
                with open(init_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 查找 __version__ = "x.x.x" 模式
                    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
                    if match:
                        current_version = match.group(1)
                    else:
                        current_version = '5.5.1'
            else:
                # 如果无法从__init__.py读取，尝试从config.yaml读取（向后兼容）
                config_file = ai_nas_root / "config.yaml"
                if config_file.exists():
                    with open(config_file, 'r', encoding='utf-8') as f:
                        config_data = yaml.safe_load(f)
                        current_version = config_data.get('app', {}).get('version', '5.5.1')
                else:
                    current_version = '5.5.1'
        except Exception:
            current_version = config.current_version  # 回退到缓存的版本
        
        # 获取最新版本信息（不触发下载）
        # 注意：为了快速响应，get_status()不自动检查FTP更新
        # FTP更新检查应该在用户明确请求时通过check_updates()进行
        latest_version = current_version
        file_size = 0
        release_notes = '无更新说明'
        
        return {
            'status': self.current_status,
            'current_version': current_version,
            'latest_version': latest_version,
            'file_size': file_size,
            'release_notes': release_notes
        }
    
    def get_available_backups(self) -> Dict[str, Any]:
        """获取可用的备份版本"""
        try:
            backups = []
            for backup_dir in config.backup_dir.iterdir():
                if backup_dir.is_dir() and backup_dir.name.startswith(config.app_name):
                    version = backup_dir.name.replace(f"{config.app_name}-", "")
                    backups.append({
                        'version': version,
                        'path': str(backup_dir),
                        'created_time': backup_dir.stat().st_mtime
                    })
            
            return {
                'success': True,
                'backups': sorted(backups, key=lambda x: x['created_time'], reverse=True)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'获取备份列表失败: {str(e)}'
            }
