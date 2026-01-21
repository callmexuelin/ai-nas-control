"""
备份执行器
负责执行数据库和文件备份
"""

import os
import shutil
import subprocess
import tarfile
import stat
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class BackupExecutor:
    """备份执行器"""
    
    def __init__(self, config):
        self.config = config
        self.backup_dir = config.backup_dir
    
    def backup_database(self, db_config: Dict[str, Any], output_file: Path) -> Dict[str, Any]:
        """
        备份PostgreSQL数据库
        
        Args:
            db_config: 数据库配置
            output_file: 输出文件路径
            
        Returns:
            备份结果
        """
        try:
            # 构建pg_dump命令
            cmd = [
                'pg_dump',
                f'--host={db_config["host"]}',
                f'--port={db_config["port"]}',
                f'--username={db_config["user"]}',
                f'--dbname={db_config["name"]}',
                '--verbose',
                '--clean',
                '--if-exists',
                '--create',
                '--format=plain',
                f'--file={output_file}'
            ]
            
            # 设置环境变量
            env = os.environ.copy()
            env['PGPASSWORD'] = db_config['password']
            
            # 执行备份
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=3600  # 1小时超时
            )
            
            if result.returncode == 0:
                file_size = output_file.stat().st_size
                return {
                    'success': True,
                    'file_path': str(output_file),
                    'file_size': file_size,
                    'message': f'数据库 {db_config["name"]} 备份成功'
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr,
                    'message': f'数据库 {db_config["name"]} 备份失败: {result.stderr}'
                }
                
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': '备份超时（超过1小时）',
                'message': f'数据库 {db_config["name"]} 备份超时'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'数据库 {db_config["name"]} 备份异常: {str(e)}'
            }
    
    def backup_directory(self, source_dir: Path, output_dir: Path) -> Dict[str, Any]:
        """
        备份目录
        
        Args:
            source_dir: 源目录
            output_dir: 输出目录
            
        Returns:
            备份结果
        """
        try:
            if not source_dir.exists():
                return {
                    'success': False,
                    'error': '源目录不存在',
                    'message': f'源目录不存在: {source_dir}'
                }
            
            # 复制目录
            shutil.copytree(
                source_dir,
                output_dir,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns(
                    '*.tmp', '*.temp', '*.log',
                    '__pycache__', '.DS_Store',
                    'Thumbs.db', '.git'
                )
            )
            
            # 计算目录大小
            total_size = sum(
                f.stat().st_size
                for f in output_dir.rglob('*')
                if f.is_file()
            )
            
            return {
                'success': True,
                'output_dir': str(output_dir),
                'total_size': total_size,
                'message': f'目录备份成功: {source_dir}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'目录备份失败: {str(e)}'
            }
    
    def create_backup_archive(self, backup_dir: Path, archive_name: Optional[str] = None) -> Dict[str, Any]:
        """
        创建备份压缩包
        
        Args:
            backup_dir: 备份目录
            archive_name: 压缩包名称（可选）
            
        Returns:
            创建结果
        """
        try:
            if not backup_dir.exists():
                return {
                    'success': False,
                    'error': '备份目录不存在',
                    'message': f'备份目录不存在: {backup_dir}'
                }
            
            if not archive_name:
                archive_name = f"{backup_dir.name}.tar.gz"
            
            archive_path = backup_dir.parent / archive_name
            
            # 创建压缩包
            with tarfile.open(archive_path, "w:gz") as tar:
                tar.add(backup_dir, arcname=backup_dir.name)
            
            # 验证压缩包是否成功创建
            if not archive_path.exists():
                return {
                    'success': False,
                    'error': '压缩包创建失败',
                    'message': '压缩包文件未生成'
                }
            
            # 获取压缩包大小
            archive_size = archive_path.stat().st_size
            
            # 删除原始备份目录（必须在压缩成功后删除）
            try:
                def handle_remove_readonly(func, path, exc):
                    """处理只读文件删除"""
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                
                # 先尝试正常删除
                shutil.rmtree(backup_dir, onerror=handle_remove_readonly)
                
                # 验证目录是否已删除
                if backup_dir.exists():
                    logger.warning(f"警告：备份目录删除失败，目录仍然存在: {backup_dir}")
                    # 强制删除，即使有只读文件
                    for root, dirs, files in os.walk(backup_dir, topdown=False):
                        for name in files:
                            file_path = os.path.join(root, name)
                            try:
                                os.chmod(file_path, stat.S_IWRITE)
                                os.remove(file_path)
                            except Exception as e:
                                logger.warning(f"无法删除文件 {file_path}: {e}")
                        for name in dirs:
                            dir_path = os.path.join(root, name)
                            try:
                                os.chmod(dir_path, stat.S_IWRITE)
                                os.rmdir(dir_path)
                            except Exception as e:
                                logger.warning(f"无法删除目录 {dir_path}: {e}")
                    # 最后删除根目录
                    try:
                        os.chmod(backup_dir, stat.S_IWRITE)
                        os.rmdir(backup_dir)
                    except Exception as e:
                        logger.error(f"无法删除备份目录 {backup_dir}: {e}")
                        raise
                else:
                    logger.info(f"备份目录已成功删除: {backup_dir}")
            except Exception as delete_error:
                # 删除失败应该记录错误，但不影响返回成功（因为压缩包已创建）
                logger.error(f"删除备份目录时出错: {delete_error}，但压缩包已成功创建")
                # 如果删除失败，记录警告但不影响备份成功
            
            return {
                'success': True,
                'archive_path': str(archive_path),
                'archive_size': archive_size,
                'message': '备份压缩包创建成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'创建压缩包失败: {str(e)}'
            }
    
    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"

