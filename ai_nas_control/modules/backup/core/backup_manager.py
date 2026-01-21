"""
备份管理器
协调数据库和文件备份
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..config.settings import BackupConfig
from .backup_executor import BackupExecutor

class BackupManager:
    """备份管理器"""
    
    def __init__(self):
        self.config = BackupConfig()
        self.executor = BackupExecutor(self.config)
        self.backup_dir = self.config.backup_dir
    
    def create_backup(
        self,
        backup_name: Optional[str] = None,
        include_core_db: bool = True,
        include_app_db: bool = True,
        include_data: bool = True,
        compress: bool = True
    ) -> Dict[str, Any]:
        """
        创建备份
        
        Args:
            backup_name: 备份名称（可选，默认使用时间戳）
            include_core_db: 是否备份核心数据库
            include_app_db: 是否备份应用数据库
            include_data: 是否备份数据文件
            compress: 是否压缩备份
            
        Returns:
            备份结果
        """
        try:
            # 生成备份名称
            if not backup_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"ai_nas_backup_{timestamp}"
            
            # 创建备份目录
            backup_path = self.backup_dir / backup_name
            backup_path.mkdir(parents=True, exist_ok=True)
            
            backup_info = {
                'backup_name': backup_name,
                'timestamp': datetime.now().isoformat(),
                'components': {
                    'core_database': False,
                    'app_database': False,
                    'data_files': False
                },
                'files': {}
            }
            
            # 1. 备份核心数据库（ai_nas）
            if include_core_db:
                core_db_config = self.config.get_core_db_config()
                core_db_file = backup_path / "ai_nas_core_database.sql"
                
                result = self.executor.backup_database(core_db_config, core_db_file)
                if result['success']:
                    backup_info['components']['core_database'] = True
                    backup_info['files']['core_database'] = str(core_db_file)
                else:
                    return {
                        'success': False,
                        'error': result.get('error', '核心数据库备份失败'),
                        'message': result.get('message', '核心数据库备份失败')
                    }
            
            # 2. 备份应用数据库（ai_nas_app）
            if include_app_db:
                app_db_config = self.config.get_app_db_config()
                app_db_file = backup_path / "ai_nas_app_database.sql"
                
                result = self.executor.backup_database(app_db_config, app_db_file)
                if result['success']:
                    backup_info['components']['app_database'] = True
                    backup_info['files']['app_database'] = str(app_db_file)
                else:
                    return {
                        'success': False,
                        'error': result.get('error', '应用数据库备份失败'),
                        'message': result.get('message', '应用数据库备份失败')
                    }
            
            # 3. 备份数据文件
            if include_data:
                data_paths = self.config.get_data_paths()
                data_root = data_paths['data_root']
                data_backup_dir = backup_path / "ai_nas_data"
                
                result = self.executor.backup_directory(data_root, data_backup_dir)
                if result['success']:
                    backup_info['components']['data_files'] = True
                    backup_info['files']['data_files'] = str(data_backup_dir)
                    backup_info['data_size'] = result.get('total_size', 0)
                else:
                    return {
                        'success': False,
                        'error': result.get('error', '数据文件备份失败'),
                        'message': result.get('message', '数据文件备份失败')
                    }
            
            # 4. 保存备份信息
            backup_info_file = backup_path / "backup_info.json"
            with open(backup_info_file, 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, indent=2, ensure_ascii=False)
            
            # 5. 压缩备份（可选）
            final_path = backup_path
            if compress:
                archive_result = self.executor.create_backup_archive(backup_path)
                if archive_result['success']:
                    final_path = Path(archive_result['archive_path'])
                    backup_info['archive_path'] = str(final_path)
                    backup_info['archive_size'] = archive_result.get('archive_size', 0)
                else:
                    # 压缩失败不影响备份，但记录错误
                    backup_info['compress_error'] = archive_result.get('error')
            
            return {
                'success': True,
                'backup_name': backup_name,
                'backup_path': str(final_path),
                'backup_info': backup_info,
                'message': '备份创建成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'备份创建失败: {str(e)}'
            }
    
    def list_backups(self) -> Dict[str, Any]:
        """
        列出所有备份
        
        Returns:
            备份列表
        """
        try:
            backups = []
            
            for item in self.backup_dir.iterdir():
                if item.is_file() and item.suffix == '.gz':
                    # 压缩包备份
                    stat = item.stat()
                    backups.append({
                        'name': item.stem,
                        'type': 'archive',
                        'path': str(item),
                        'size': stat.st_size,
                        'created': datetime.fromtimestamp(stat.st_ctime).isoformat()
                    })
                elif item.is_dir() and not item.name.startswith('.'):
                    # 目录备份
                    stat = item.stat()
                    size = self._get_directory_size(item)
                    backups.append({
                        'name': item.name,
                        'type': 'directory',
                        'path': str(item),
                        'size': size,
                        'created': datetime.fromtimestamp(stat.st_ctime).isoformat()
                    })
            
            # 按创建时间排序
            backups.sort(key=lambda x: x['created'], reverse=True)
            
            return {
                'success': True,
                'backups': backups,
                'count': len(backups)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'列出备份失败: {str(e)}'
            }
    
    def get_backup_info(self, backup_name: str) -> Dict[str, Any]:
        """
        获取备份信息
        
        Args:
            backup_name: 备份名称
            
        Returns:
            备份信息
        """
        try:
            backup_path = self.backup_dir / backup_name
            
            if backup_path.suffix == '.gz':
                # 压缩包，需要解压查看信息
                return {
                    'success': True,
                    'type': 'archive',
                    'path': str(backup_path),
                    'size': backup_path.stat().st_size,
                    'note': '压缩包备份，无法直接查看详细信息'
                }
            
            if not backup_path.exists():
                return {
                    'success': False,
                    'error': '备份不存在',
                    'message': f'备份不存在: {backup_name}'
                }
            
            # 读取备份信息
            backup_info_file = backup_path / "backup_info.json"
            if backup_info_file.exists():
                with open(backup_info_file, 'r', encoding='utf-8') as f:
                    backup_info = json.load(f)
                
                return {
                    'success': True,
                    'backup_info': backup_info
                }
            else:
                return {
                    'success': True,
                    'type': 'directory',
                    'path': str(backup_path),
                    'note': '备份信息文件不存在'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'获取备份信息失败: {str(e)}'
            }
    
    def _get_directory_size(self, path: Path) -> int:
        """获取目录大小"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        total_size += os.path.getsize(filepath)
        except Exception:
            pass
        return total_size

