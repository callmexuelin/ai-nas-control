"""
版本检查模块
MVP版本 - 简单的版本比较和检查
"""

import requests
import json
import zipfile
import yaml
import tempfile
import subprocess
from typing import Dict, Any, Optional
from pathlib import Path
from ..config.settings import config

class VersionChecker:
    """版本检查器"""
    
    def __init__(self):
        self.current_version = config.current_version
    
    def check_for_updates(self) -> Dict[str, Any]:
        """
        检查是否有可用更新
        
        Returns:
            Dict包含更新信息
        """
        try:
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
                current_version = self.current_version  # 回退到缓存的版本
            
            # 根据配置选择使用 HTTP 或 FTP 检查更新
            if config.use_http:
                response = self._check_http_updates()
            else:
                response = self._check_ftp_updates()
            
            if response.get('success'):
                latest_version = response.get('latest_version')
                if self._is_newer_version(latest_version, current_version):
                    return {
                        'has_update': True,
                        'current_version': current_version,
                        'latest_version': latest_version,
                        'download_url': response.get('download_url'),
                        'release_notes': response.get('release_notes', ''),
                        'file_size': response.get('file_size', 0)
                    }
            
            return {
                'has_update': False,
                'current_version': current_version,
                'latest_version': current_version
            }
            
        except Exception as e:
            return {
                'has_update': False,
                'error': str(e),
                'current_version': self.current_version
            }
    
    def _mock_version_check(self) -> Dict[str, Any]:
        """
        模拟版本检查API
        在实际实现中，这里会调用真实的服务器
        """
        # 模拟服务器响应
        mock_versions = {
            "5.0.0": {
                "latest_version": "5.1.0",
                "download_url": "https://updates.ai-nas.com/downloads/ai-nas-5.1.0.tar.gz",
                "file_size": 52428800,  # 50MB
                "release_notes": "修复了一些bug，提升了性能"
            },
            "5.1.0": {
                "latest_version": "5.1.0",
                "download_url": "",
                "file_size": 0,
                "release_notes": ""
            }
        }
        
        # 根据当前版本返回模拟数据
        if self.current_version in mock_versions:
            return {
                'success': True,
                **mock_versions[self.current_version]
            }
        else:
            # 默认返回有更新
            return {
                'success': True,
                'latest_version': '5.1.0',
                'download_url': 'https://updates.ai-nas.com/downloads/ai-nas-5.1.0.tar.gz',
                'file_size': 52428800,
                'release_notes': '新版本更新'
            }
    
    def _is_newer_version(self, version1: str, version2: str) -> bool:
        """
        比较版本号，判断version1是否比version2新
        
        Args:
            version1: 版本号1
            version2: 版本号2
            
        Returns:
            True if version1 > version2
        """
        try:
            v1_parts = [int(x) for x in version1.split('.')]
            v2_parts = [int(x) for x in version2.split('.')]
            
            # 补齐版本号长度
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_len - len(v1_parts)))
            v2_parts.extend([0] * (max_len - len(v2_parts)))
            
            return v1_parts > v2_parts
        except Exception:
            return False
    
    def _check_http_updates(self) -> Dict[str, Any]:
        """
        通过HTTP检查更新（从versions.json获取版本信息）
        """
        try:
            import requests
            
            # 获取 versions.json URL
            versions_url = config.get_version_check_url()
            
            # 请求 versions.json，添加超时设置
            response = requests.get(versions_url, timeout=30)
            response.raise_for_status()
            
            # 解析 JSON
            versions_data = response.json()
            
            # 获取最新版本
            latest_version = versions_data.get('latest_version')
            if not latest_version:
                return {'success': False, 'error': 'versions.json 中未找到 latest_version'}
            
            # 从 versions 数组中找到最新版本的信息
            versions = versions_data.get('versions', [])
            latest_version_info = None
            for version_info in versions:
                if version_info.get('version') == latest_version:
                    latest_version_info = version_info
                    break
            
            if not latest_version_info:
                return {'success': False, 'error': f'未找到版本 {latest_version} 的信息'}
            
            # 返回版本信息
            return {
                'success': True,
                'latest_version': latest_version,
                'download_url': latest_version_info.get('download_url', ''),
                'file_size': latest_version_info.get('file_size', 0),
                'release_notes': latest_version_info.get('release_notes', f'版本 {latest_version} 更新'),
                'release_date': latest_version_info.get('release_date', '')
            }
            
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'HTTP请求失败: {str(e)}'}
        except json.JSONDecodeError as e:
            return {'success': False, 'error': f'解析 versions.json 失败: {str(e)}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _check_ftp_updates(self) -> Dict[str, Any]:
        """
        通过FTP检查更新
        """
        try:
            import subprocess
            import tempfile
            import zipfile
            import yaml
            from pathlib import Path
            
            # FTP服务器信息
            ftp_host = config.ftp_host
            ftp_port = config.ftp_port
            ftp_path = config.ftp_path.strip('./').strip('/')
            
            # 构建FTP URL（支持认证）
            if ftp_path == '':
                ftp_url = f"ftp://{ftp_host}:{ftp_port}/"
            else:
                ftp_url = f"ftp://{ftp_host}:{ftp_port}/{ftp_path}/"
            
            # 构建curl命令，支持FTP认证，添加超时设置（连接15秒，总超时30秒）
            # 使用 --disable-epsv --ftp-pasv 禁用被动模式，尝试使用主动模式或配置正确的被动模式
            # 如果服务器在NAT后面，可以使用 --ftp-port 指定被动模式的IP地址
            curl_cmd = ['curl', '-s', '--connect-timeout', '15', '--max-time', '30', 
                       '--disable-epsv', '--ftp-pasv', ftp_url]
            if config.ftp_username and config.ftp_password:
                # 使用 -u 参数传递用户名和密码
                curl_cmd = ['curl', '-s', '--connect-timeout', '15', '--max-time', '30',
                          '--disable-epsv', '--ftp-pasv',
                          '-u', f"{config.ftp_username}:{config.ftp_password}", ftp_url]
            
            # 获取文件列表（带超时，总超时35秒）
            result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=35)
            if result.returncode != 0:
                return {'success': False, 'error': '无法连接FTP服务器'}
            
            # 解析文件列表，查找版本文件
            files = result.stdout.strip().split('\n')
            version_files = []
            
            for line in files:
                if 'ai_nas_v' in line and '.zip' in line:
                    # 提取文件名和大小
                    parts = line.split()
                    if len(parts) >= 5:
                        filename = parts[-1]
                        file_size = int(parts[4])
                        version_files.append({
                            'filename': filename,
                            'size': file_size,
                            'url': f"{ftp_url}{filename}"
                        })
            
            if not version_files:
                return {'success': False, 'error': '未找到版本文件'}
            
            # 选择最新的版本文件（按版本号排序）
            latest_file = self._get_latest_version_file(version_files)
            
            # 下载并检查版本信息
            download_dir = config.download_dir
            download_dir.mkdir(parents=True, exist_ok=True)
            download_file = download_dir / latest_file['filename']
            
            # 检查文件是否已存在
            if download_file.exists():
                print(f"文件已存在，跳过下载: {download_file}")
            else:
                # 下载文件（支持FTP认证，添加超时设置）
                print(f"正在下载: {latest_file['url']} -> {download_file}")
                download_cmd = ['curl', '--connect-timeout', '30', '--max-time', '600', 
                              '-o', str(download_file), latest_file['url']]
                if config.ftp_username and config.ftp_password:
                    # 使用 -u 参数传递用户名和密码
                    download_cmd = ['curl', '--connect-timeout', '30', '--max-time', '600',
                                  '-u', f"{config.ftp_username}:{config.ftp_password}", 
                                  '-o', str(download_file), latest_file['url']]
                download_result = subprocess.run(download_cmd, capture_output=True, timeout=610)
                
                if download_result.returncode != 0:
                    return {'success': False, 'error': '下载文件失败'}
            
            # 提取版本信息
            version_info = self._extract_version_from_zip(download_file)
            
            if version_info:
                return {
                    'success': True,
                    'latest_version': version_info['version'],
                    'download_url': latest_file['url'],
                    'file_size': latest_file['size'],
                    'release_notes': f"版本 {version_info['version']} 更新"
                }
            else:
                return {'success': False, 'error': '无法提取版本信息'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _extract_version_from_zip(self, zip_path: Path) -> Optional[Dict[str, Any]]:
        """从ZIP文件中提取版本信息"""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_file:
                # 优先检查 app/__init__.py 文件
                init_files = [name for name in zip_file.namelist() 
                             if name.endswith('/app/__init__.py') and 'ai_nas/' in name]
                
                if init_files:
                    init_file = init_files[0]
                    content = zip_file.read(init_file).decode('utf-8')
                    
                    # 查找 __version__ = "x.x.x" 模式
                    import re
                    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
                    if match:
                        return {
                            'version': match.group(1),
                            'source': init_file
                        }
                
                # 如果找不到 __init__.py，回退到检查 config.yaml
                config_files = [name for name in zip_file.namelist() 
                                if name == 'ai_nas/config.yaml' or 
                                   (name.endswith('/config.yaml') and 'ai_nas/' in name and name.count('/') <= 2)]
                
                if config_files:
                    config_file = config_files[0]
                    content = zip_file.read(config_file).decode('utf-8')
                    config_data = yaml.safe_load(content)
                    
                    if 'app' in config_data and 'version' in config_data['app']:
                        return {
                            'version': config_data['app']['version'],
                            'source': config_file
                        }
            
            return None
            
        except Exception as e:
            print(f"提取版本信息失败: {e}")
            return None
    
    def _get_latest_version_file(self, version_files: list) -> Dict[str, Any]:
        """从版本文件列表中选择最新版本"""
        import re
        
        def extract_version_from_filename(filename: str) -> str:
            """从文件名提取版本号"""
            # 支持格式: ai_nas_v5.0.1.zip, ai-nas-5.0.1.tar.gz
            patterns = [
                r'ai_nas_v(\d+\.\d+\.\d+)',
                r'ai-nas-(\d+\.\d+\.\d+)',
                r'v(\d+\.\d+\.\d+)',
                r'(\d+\.\d+\.\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, filename)
                if match:
                    return match.group(1)
            
            return "0.0.0"  # 默认版本
        
        def version_tuple(version: str):
            """将版本号转换为元组用于比较"""
            try:
                return tuple(map(int, version.split('.')))
            except:
                return (0, 0, 0)
        
        # 为每个文件添加版本信息
        files_with_version = []
        for file_info in version_files:
            filename = file_info['filename']
            version = extract_version_from_filename(filename)
            files_with_version.append({
                **file_info,
                'version': version,
                'version_tuple': version_tuple(version)
            })
        
        # 按版本号排序，选择最新的
        latest_file = max(files_with_version, key=lambda x: x['version_tuple'])
        
        print(f"找到版本文件: {[f['filename'] + ' (' + f['version'] + ')' for f in files_with_version]}")
        print(f"选择最新版本: {latest_file['filename']} (版本: {latest_file['version']})")
        
        return latest_file
    
    def get_version_info(self) -> Dict[str, Any]:
        """获取当前版本信息"""
        return {
            'current_version': self.current_version,
            'app_name': config.app_name
        }
