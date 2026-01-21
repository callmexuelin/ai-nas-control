"""
下载管理器
MVP版本 - 简单的文件下载功能
"""

import requests
import os
from pathlib import Path
from typing import Callable, Optional, Dict, Any
from ..config.settings import config

class Downloader:
    """文件下载器"""
    
    def __init__(self):
        self.download_dir = config.download_dir
    
    def download_file(self, url: str, filename: str, 
                     progress_callback: Optional[Callable[[int, int], None]] = None) -> Dict[str, Any]:
        """
        下载文件
        
        Args:
            url: 下载URL
            filename: 本地文件名
            progress_callback: 进度回调函数 (downloaded, total)
            
        Returns:
            下载结果字典
        """
        try:
            import subprocess
            
            file_path = self.download_dir / filename
            
            # 如果文件已存在，跳过下载
            if file_path.exists():
                file_size = file_path.stat().st_size
                return {
                    'success': True,
                    'file_path': str(file_path),
                    'file_size': file_size,
                    'message': '文件已存在，跳过下载'
                }
            
            # 使用curl下载文件，添加进度显示
            print(f"正在下载: {url}")
            print(f"目标文件: {file_path}")
            
            # 构建curl命令，支持FTP认证
            curl_cmd = ['curl', '-L', '--progress-bar', '-o', str(file_path), url]
            # 如果是FTP URL且配置了用户名密码，添加认证
            if url.startswith('ftp://') or url.startswith('ftps://'):
                if config.ftp_username and config.ftp_password:
                    curl_cmd = ['curl', '-L', '--progress-bar', '-u', 
                              f"{config.ftp_username}:{config.ftp_password}", 
                              '-o', str(file_path), url]
            
            # 使用curl下载，显示进度条
            result = subprocess.run(curl_cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "未知错误"
                print(f"curl下载失败: {error_msg}")
                return {
                    'success': False,
                    'error': f'curl下载失败: {error_msg}',
                    'message': f'下载失败: {error_msg}'
                }
            
            # 获取文件大小
            if file_path.exists():
                file_size = file_path.stat().st_size
                return {
                    'success': True,
                    'file_path': str(file_path),
                    'file_size': file_size,
                    'message': '下载完成'
                }
            else:
                return {
                    'success': False,
                    'error': '下载的文件不存在',
                    'message': '下载失败: 文件不存在'
                }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'下载失败: {str(e)}'
            }
    
    def download_upgrade_package(self, version: str, 
                               progress_callback: Optional[Callable[[int, int], None]] = None) -> Dict[str, Any]:
        """
        下载升级包
        
        Args:
            version: 目标版本
            progress_callback: 进度回调函数
            
        Returns:
            下载结果
        """
        # 构建下载URL
        download_url = config.get_download_url(version)
        filename = f"ai_nas_v{version}.zip"
        
        return self.download_file(download_url, filename, progress_callback)
    
    def download_upgrade_package_from_url(self, download_url: str, filename: str,
                                        progress_callback: Optional[Callable[[int, int], None]] = None) -> Dict[str, Any]:
        """
        从指定URL下载升级包
        
        Args:
            download_url: 下载URL
            filename: 文件名
            progress_callback: 进度回调函数
            
        Returns:
            下载结果
        """
        return self.download_file(download_url, filename, progress_callback)
    
    def get_download_progress(self, filename: str) -> Dict[str, Any]:
        """
        获取下载进度（如果文件正在下载）
        
        Args:
            filename: 文件名
            
        Returns:
            进度信息
        """
        file_path = self.download_dir / filename
        
        if file_path.exists():
            file_size = file_path.stat().st_size
            return {
                'exists': True,
                'file_size': file_size,
                'file_path': str(file_path)
            }
        else:
            return {
                'exists': False,
                'file_size': 0,
                'file_path': str(file_path)
            }
    
    def cleanup_downloads(self, keep_latest: int = 3) -> Dict[str, Any]:
        """
        清理旧的下载文件
        
        Args:
            keep_latest: 保留最新的文件数量
            
        Returns:
            清理结果
        """
        try:
            # 获取所有下载文件
            files = list(self.download_dir.glob("ai_nas_v*.zip"))
            
            if len(files) <= keep_latest:
                return {
                    'success': True,
                    'cleaned': 0,
                    'message': '无需清理'
                }
            
            # 按修改时间排序，删除最旧的文件
            files.sort(key=lambda x: x.stat().st_mtime)
            files_to_delete = files[:-keep_latest]
            
            deleted_count = 0
            for file_path in files_to_delete:
                try:
                    file_path.unlink()
                    deleted_count += 1
                except Exception as e:
                    print(f"删除文件失败 {file_path}: {e}")
            
            return {
                'success': True,
                'cleaned': deleted_count,
                'message': f'清理了 {deleted_count} 个文件'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'清理失败: {str(e)}'
            }
