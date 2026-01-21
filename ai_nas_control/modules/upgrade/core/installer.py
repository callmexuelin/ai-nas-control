"""
安装管理器
MVP版本 - 简单的应用安装和备份功能
"""

import shutil
import zipfile
import subprocess
import time
import psutil
from pathlib import Path
from typing import Dict, Any, List
from ..config.settings import config

class Installer:
    """应用安装器"""
    
    def __init__(self):
        self.ai_nas_root = config.ai_nas_root
        self.backup_dir = config.backup_dir
        # 从配置获取保护规则
        self.protected_directories = config.protected_directories
        self.merge_config_files = config.merge_config_files
        self.preserve_files = config.preserve_files
        self.protected_config_keys = config.protected_config_keys
        self.exclude_patterns = config.exclude_patterns
    
    def backup_current_version(self, version: str) -> Dict[str, Any]:
        """
        备份当前版本
        
        Args:
            version: 当前版本号
            
        Returns:
            备份结果
        """
        try:
            backup_path = config.get_backup_path(version)
            
            # 如果备份目录已存在，先删除
            if backup_path.exists():
                shutil.rmtree(backup_path)
            
            # 创建备份
            shutil.copytree(self.ai_nas_root, backup_path)
            
            return {
                'success': True,
                'backup_path': str(backup_path),
                'message': f'版本 {version} 备份完成'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'备份失败: {str(e)}'
            }
    
    def stop_ai_nas_processes(self) -> Dict[str, Any]:
        """
        停止AI-NAS相关进程（包括systemd服务）
        
        Returns:
            停止结果
        """
        try:
            stopped_processes = []
            
            # 首先尝试停止systemd服务
            self._stop_systemd_service()
            
            # 查找并停止相关进程
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    
                    # 更精确的AI-NAS进程检测，避免误杀SSH连接
                    is_ai_nas_process = False
                    
                    # 检查特定的AI-NAS进程模式
                    if any(pattern in cmdline for pattern in [
                        'desktop_app.py',
                        'app/server.py',
                        'uvicorn app.main:app',
                        'python -m uvicorn app.main:app',
                        'uvicorn main:app',
                        'python -m uvicorn main:app',
                        'quick_start.sh',
                        'start.py',
                        'multiprocessing.spawn'
                    ]):
                        is_ai_nas_process = True
                    
                    # 排除升级服务本身
                    if 'upgrade' in cmdline.lower():
                        is_ai_nas_process = False
                    
                    # 排除SSH相关进程
                    if any(ssh_keyword in cmdline.lower() for ssh_keyword in [
                        'ssh', 'sshd', 'bash', 'zsh', 'terminal'
                    ]):
                        is_ai_nas_process = False
                    
                    if is_ai_nas_process:
                        print(f"停止AI-NAS进程: {proc.info['name']} (PID: {proc.info['pid']}) - {cmdline}")
                        proc.terminate()
                        stopped_processes.append({
                            'pid': proc.info['pid'],
                            'name': proc.info['name'],
                            'cmdline': cmdline
                        })
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            # 等待进程完全停止
            time.sleep(3)
            
            # 强制杀死仍在运行的AI-NAS进程
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    
                    # 使用相同的精确检测逻辑
                    is_ai_nas_process = False
                    if any(pattern in cmdline for pattern in [
                        'desktop_app.py',
                        'uvicorn app.main:app',
                        'python -m uvicorn app.main:app',
                        'uvicorn main:app',
                        'python -m uvicorn main:app',
                        'quick_start.sh',
                        'start.py'
                    ]):
                        is_ai_nas_process = True
                    
                    # 排除升级服务和SSH相关进程
                    if 'upgrade' in cmdline.lower() or any(ssh_keyword in cmdline.lower() for ssh_keyword in [
                        'ssh', 'sshd', 'bash', 'zsh', 'terminal'
                    ]):
                        is_ai_nas_process = False
                    
                    if is_ai_nas_process:
                        print(f"强制杀死AI-NAS进程: {proc.info['name']} (PID: {proc.info['pid']}) - {cmdline}")
                        proc.kill()
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            return {
                'success': True,
                'stopped_processes': stopped_processes,
                'message': f'停止了 {len(stopped_processes)} 个进程'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'停止进程失败: {str(e)}'
            }
    
    def _stop_systemd_service(self) -> bool:
        """
        停止systemd服务（不包括升级服务本身）
        
        Returns:
            是否成功停止
        """
        try:
            # 检查常见的systemd服务名称（仅用户服务，排除升级服务本身）
            service_configs = [
                # 用户服务（优先，但不包括升级服务本身）
                {'name': 'ai-nas.service', 'user': True},
                {'name': 'quickstart.service', 'user': True},
                {'name': 'ainas.service', 'user': True},
            ]
            
            for service_config in service_configs:
                service_name = service_config['name']
                is_user_service = service_config['user']
                
                try:
                    # 构建检查命令
                    if is_user_service:
                        check_cmd = ['systemctl', '--user', 'is-active', service_name]
                        stop_cmd = ['--user', 'stop', service_name]
                    else:
                        check_cmd = ['systemctl', 'is-active', service_name]
                        stop_cmd = ['stop', service_name]
                    
                    # 检查服务是否存在且正在运行
                    result = subprocess.run(
                        check_cmd,
                        capture_output=True, text=True, timeout=5
                    )
                    
                    if result.returncode == 0 and result.stdout.strip() == 'active':
                        print(f"🛑 停止systemd服务: {service_name} ({'用户服务' if is_user_service else '系统服务'})")
                        
                        # 尝试停止服务
                        stop_result = self._run_systemctl_command(stop_cmd)
                        
                        if stop_result['success']:
                            print(f"✅ systemd服务 {service_name} 已停止")
                            return True
                        else:
                            print(f"⚠️ 停止systemd服务失败: {stop_result['error']}")
                            
                except subprocess.TimeoutExpired:
                    print(f"⚠️ 停止systemd服务超时: {service_name}")
                except FileNotFoundError:
                    # systemctl命令不存在，跳过
                    pass
                except Exception as e:
                    print(f"⚠️ 检查systemd服务时出错: {e}")
            
            return False
            
        except Exception as e:
            print(f"⚠️ systemd服务管理出错: {e}")
            return False
    
    def _run_systemctl_command(self, args: list) -> dict:
        """
        执行 systemctl 命令（仅使用直接执行方式）
        
        Args:
            args: systemctl 命令参数列表
            
        Returns:
            执行结果字典
        """
        # 只使用直接执行方式
        try:
            result = subprocess.run(
                ['systemctl'] + args,
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return {'success': True, 'output': result.stdout}
            else:
                return {
                    'success': False,
                    'error': f'systemctl命令失败: {result.stderr.strip()}'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'systemctl命令执行异常: {e}'
            }
    
    def _restart_systemd_service(self) -> bool:
        """
        重启systemd服务（不包括升级服务本身）
        
        Returns:
            是否成功重启
        """
        try:
            # 检查常见的systemd服务名称（仅用户服务，排除升级服务本身）
            service_configs = [
                # 用户服务（优先，但不包括升级服务本身）
                {'name': 'ai-nas.service', 'user': True},
                {'name': 'quickstart.service', 'user': True},
                {'name': 'ainas.service', 'user': True},
            ]
            
            for service_config in service_configs:
                service_name = service_config['name']
                is_user_service = service_config['user']
                
                try:
                    # 构建检查命令
                    if is_user_service:
                        check_cmd = ['systemctl', '--user', 'list-unit-files', service_name]
                        restart_cmd = ['--user', 'restart', service_name]
                    else:
                        check_cmd = ['systemctl', 'list-unit-files', service_name]
                        restart_cmd = ['restart', service_name]
                    
                    # 检查服务是否存在
                    result = subprocess.run(
                        check_cmd,
                        capture_output=True, text=True, timeout=5
                    )
                    
                    if result.returncode == 0 and service_name in result.stdout:
                        print(f"🔄 重启systemd服务: {service_name} ({'用户服务' if is_user_service else '系统服务'})")
                        
                        # 使用智能权限方式重启服务
                        restart_result = self._run_systemctl_command(restart_cmd)
                        
                        if restart_result['success']:
                            print(f"✅ systemd服务 {service_name} 已重启")
                            return True
                        else:
                            print(f"⚠️ 重启systemd服务失败: {restart_result['error']}")
                            
                except subprocess.TimeoutExpired:
                    print(f"⚠️ 重启systemd服务超时: {service_name}")
                except FileNotFoundError:
                    # systemctl命令不存在，跳过
                    pass
                except Exception as e:
                    print(f"⚠️ 检查systemd服务时出错: {e}")
            
            return False
            
        except Exception as e:
            print(f"⚠️ systemd服务管理出错: {e}")
            return False
    
    def extract_upgrade_package(self, package_path: str, target_dir: str) -> Dict[str, Any]:
        """
        解压升级包
        
        Args:
            package_path: 升级包路径
            target_dir: 目标目录
            
        Returns:
            解压结果
        """
        try:
            package_file = Path(package_path)
            if not package_file.exists():
                return {
                    'success': False,
                    'error': '升级包文件不存在',
                    'message': f'文件不存在: {package_path}'
                }
            
            # 创建临时解压目录
            temp_extract_dir = Path(target_dir) / "temp_extract"
            if temp_extract_dir.exists():
                shutil.rmtree(temp_extract_dir)
            temp_extract_dir.mkdir(parents=True)
            
            # 解压文件
            with zipfile.ZipFile(package_path, 'r') as zip_ref:
                zip_ref.extractall(temp_extract_dir)
            
            return {
                'success': True,
                'extract_dir': str(temp_extract_dir),
                'message': '升级包解压完成'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'解压失败: {str(e)}'
            }
    
    def install_new_version(self, extract_dir: str) -> Dict[str, Any]:
        """
        安装新版本
        
        Args:
            extract_dir: 解压目录
            
        Returns:
            安装结果
        """
        try:
            extract_path = Path(extract_dir)
            
            # 查找解压后的应用目录
            app_dirs = [d for d in extract_path.iterdir() if d.is_dir()]
            if not app_dirs:
                return {
                    'success': False,
                    'error': '升级包中未找到应用目录',
                    'message': '升级包格式错误'
                }
            
            # 假设第一个目录是应用目录
            new_app_dir = app_dirs[0]
            
            # 备份当前版本（如果还没有备份）
            current_version = config.current_version
            backup_result = self.backup_current_version(current_version)
            if not backup_result['success']:
                return backup_result
            
            # 停止当前进程
            stop_result = self.stop_ai_nas_processes()
            if not stop_result['success']:
                return stop_result
            
            # 备份重要配置文件和数据库文件
            config_backup = self.ai_nas_root / "config.yaml.backup"
            env_backup = self.ai_nas_root / ".env.backup"
            alembic_backup = self.ai_nas_root / "alembic.ini.backup"
            alembic_versions_backup = self.ai_nas_root / "alembic_versions_backup"
            log_backup = self.ai_nas_root / "desktop_app.log.backup"
            
            # 备份配置文件
            if (self.ai_nas_root / "config.yaml").exists():
                shutil.copy2(self.ai_nas_root / "config.yaml", config_backup)
            if (self.ai_nas_root / ".env").exists():
                shutil.copy2(self.ai_nas_root / ".env", env_backup)
            if (self.ai_nas_root / "alembic.ini").exists():
                shutil.copy2(self.ai_nas_root / "alembic.ini", alembic_backup)
            if (self.ai_nas_root / "desktop_app.log").exists():
                shutil.copy2(self.ai_nas_root / "desktop_app.log", log_backup)
            
            # 备份alembic版本目录
            if (self.ai_nas_root / "alembic" / "versions").exists():
                shutil.copytree(self.ai_nas_root / "alembic" / "versions", alembic_versions_backup)
            
            # 删除当前版本（保留受保护的目录）
            print(f"🗑️  开始删除旧版本文件（保留受保护的目录）...")
            print(f"   受保护的目录: {', '.join(self.protected_directories)}")
            for item in self.ai_nas_root.iterdir():
                # 跳过受保护的目录和备份文件
                if (item.name in self.protected_directories or 
                    item.name.endswith('.backup') or
                    self._is_protected_file(item)):
                    print(f"   🔒 跳过保护项: {item.name}")
                    continue
                
                if item.is_dir():
                    try:
                        shutil.rmtree(item)
                        print(f"   🗑️  删除目录: {item.name}")
                    except Exception as e:
                        print(f"   ⚠️  删除目录失败: {item.name} - {e}")
                else:
                    try:
                        item.unlink()
                        print(f"   🗑️  删除文件: {item.name}")
                    except Exception as e:
                        print(f"   ⚠️  删除文件失败: {item.name} - {e}")
            
            # 复制新版本文件
            print(f"📋 开始复制新版本文件...")
            print(f"   源目录: {new_app_dir}")
            print(f"   目标目录: {self.ai_nas_root}")
            
            copied_files = []
            for item in new_app_dir.iterdir():
                dest_path = self.ai_nas_root / item.name
                
                # 跳过受保护的目录
                if item.is_dir() and item.name in self.protected_directories:
                    print(f"   🔒 跳过受保护目录: {item.name}")
                    continue
                
                # 跳过需要完全保留的文件
                if not item.is_dir() and item.name in self.preserve_files:
                    print(f"   🔒 跳过保留文件: {item.name}")
                    continue
                
                if item.is_dir():
                    # 如果目标目录已存在，先删除再复制
                    if dest_path.exists():
                        # 但如果是受保护目录，不应该删除
                        if dest_path.name in self.protected_directories:
                            print(f"   🔒 目标目录是受保护目录，跳过: {item.name}")
                            continue
                        print(f"   🔄 目标目录已存在，先删除: {item.name}")
                        try:
                            shutil.rmtree(dest_path)
                        except PermissionError as e:
                            print(f"   ⚠️  删除目录失败（权限不足）: {item.name} - {e}")
                            print(f"   💡 尝试使用 sudo 删除...")
                            import subprocess
                            result = subprocess.run(['sudo', 'rm', '-rf', str(dest_path)], 
                                                  capture_output=True, text=True)
                            if result.returncode != 0:
                                print(f"   ❌ sudo 删除失败: {result.stderr}")
                                continue
                            print(f"   ✅ sudo 删除成功: {item.name}")
                    
                    shutil.copytree(item, dest_path)
                    print(f"   📁 复制目录: {item.name}")
                else:
                    shutil.copy2(item, dest_path)
                    copied_files.append(item.name)
                    print(f"   📄 复制文件: {item.name}")
            
            print(f"✅ 文件复制完成，共复制 {len(copied_files)} 个文件")
            if 'config.yaml' in copied_files:
                print(f"   ✅ config.yaml 已复制")
            else:
                print(f"   ⚠️  config.yaml 未在复制列表中")
            
            # 设置关键脚本的执行权限
            self._set_executable_permissions()
            
            # 检查复制后的config.yaml是否存在
            config_file = self.ai_nas_root / "config.yaml"
            if config_file.exists():
                print(f"   ✅ 复制后config.yaml存在: {config_file}")
            else:
                print(f"   ❌ 复制后config.yaml不存在: {config_file}")
            
            # 智能合并配置文件
            merge_result = self._merge_config_files(config_backup, self.ai_nas_root / "config.yaml")
            if not merge_result['success']:
                print(f"⚠️  配置合并失败: {merge_result['error']}")
                print(f"   调试信息: {merge_result.get('debug_info', '')}")
            else:
                print(f"✅ 配置合并成功: {merge_result['message']}")
                print(f"   调试信息: {merge_result.get('debug_info', '')}")
            
            # 恢复重要文件
            if env_backup.exists():
                shutil.copy2(env_backup, self.ai_nas_root / ".env")
            if alembic_backup.exists():
                shutil.copy2(alembic_backup, self.ai_nas_root / "alembic.ini")
            if log_backup.exists():
                shutil.copy2(log_backup, self.ai_nas_root / "desktop_app.log")
            
            # 恢复alembic版本目录
            if alembic_versions_backup.exists():
                # 删除新版本的versions目录
                versions_dir = self.ai_nas_root / "alembic" / "versions"
                if versions_dir.exists():
                    shutil.rmtree(versions_dir)
                # 恢复旧版本的versions目录
                shutil.copytree(alembic_versions_backup, versions_dir)
            
            # 清理备份文件
            config_backup.unlink(missing_ok=True)
            env_backup.unlink(missing_ok=True)
            alembic_backup.unlink(missing_ok=True)
            log_backup.unlink(missing_ok=True)
            if alembic_versions_backup.exists():
                shutil.rmtree(alembic_versions_backup)
            
            # 🆕 执行数据库迁移
            print(f"🔄 开始执行数据库迁移...")
            migration_result = self.run_database_migrations()
            if migration_result['success']:
                print(f"✅ 数据库迁移完成: {migration_result['message']}")
            else:
                print(f"⚠️ 数据库迁移失败: {migration_result['message']}")
                # 不中断安装，但记录警告
            
            # 清理临时目录
            shutil.rmtree(extract_path)
            
            return {
                'success': True,
                'message': '新版本安装完成',
                'migration_status': migration_result.get('status', 'unknown')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'安装失败: {str(e)}'
            }
    
    def _merge_config_files(self, old_config_path: Path, new_config_path: Path):
        """
        智能合并配置文件
        
        Args:
            old_config_path: 旧配置文件路径
            new_config_path: 新配置文件路径
            
        Returns:
            合并结果和调试信息
        """
        try:
            import yaml
            
            print(f"🔧 开始合并配置文件...")
            print(f"   旧配置: {old_config_path}")
            print(f"   新配置: {new_config_path}")
            
            # 读取旧配置
            old_config = {}
            if old_config_path.exists():
                with open(old_config_path, 'r', encoding='utf-8') as f:
                    old_config = yaml.safe_load(f) or {}
                print(f"📖 读取旧配置: {len(old_config)} 个配置项")
            else:
                print(f"⚠️  旧配置文件不存在: {old_config_path}")
            
            # 读取新配置
            new_config = {}
            if new_config_path.exists():
                with open(new_config_path, 'r', encoding='utf-8') as f:
                    new_config = yaml.safe_load(f) or {}
                print(f"📖 读取新配置: {len(new_config)} 个配置项")
            else:
                print(f"⚠️  新配置文件不存在: {new_config_path}")
            
            # 检查配置是否为空
            if not old_config and not new_config:
                print(f"❌ 新旧配置文件都为空，无法合并")
                return
            
            if not new_config:
                print(f"❌ 新配置文件为空，使用旧配置")
                merged_config = old_config
            elif not old_config:
                print(f"ℹ️  旧配置文件为空，使用新配置")
                merged_config = new_config
            else:
                print(f"🔄 开始合并配置...")
                
                # 合并策略：
                # 1. 使用新版本的版本号
                # 2. 保留旧版本的用户自定义配置
                # 3. 使用新版本的默认配置
                
                merged_config = new_config.copy()  # 以新版本为基础
                
                # 使用配置中的保护键列表
                # 从配置中解析保护键
                user_custom_keys = []
                nested_sensitive_keys = {}
                
                for key_path in self.protected_config_keys:
                    keys = key_path.split('.')
                    if len(keys) == 1:
                        # 顶级键，如 'database', 'redis'
                        if keys[0] not in user_custom_keys:
                            user_custom_keys.append(keys[0])
                    elif len(keys) == 2:
                        # 二级键，如 'ai.llm' - 需要保留整个 llm 配置
                        parent_key = keys[0]
                        child_key = keys[1]
                        if parent_key not in user_custom_keys:
                            user_custom_keys.append(parent_key)
                        if parent_key not in nested_sensitive_keys:
                            nested_sensitive_keys[parent_key] = []
                        if child_key not in nested_sensitive_keys[parent_key]:
                            nested_sensitive_keys[parent_key].append(child_key)
                    elif len(keys) == 3:
                        # 三级键，如 'ai.llm.api_key' - 需要保留整个 llm 配置（包含 api_key）
                        parent_key = keys[0]
                        child_key = keys[1]  # 第二级是敏感子配置，如 'llm', 'vlm'
                        if parent_key not in user_custom_keys:
                            user_custom_keys.append(parent_key)
                        if parent_key not in nested_sensitive_keys:
                            nested_sensitive_keys[parent_key] = []
                        if child_key not in nested_sensitive_keys[parent_key]:
                            nested_sensitive_keys[parent_key].append(child_key)
                
                for key in user_custom_keys:
                    if key in old_config:
                        if key in new_config:
                            # 深度合并用户配置 - 优先保留用户原有配置
                            if isinstance(old_config[key], dict) and isinstance(new_config[key], dict):
                                # 检查是否为需要特殊处理的嵌套配置
                                if key in nested_sensitive_keys:
                                    # 对于ai配置，完整保留用户配置，只添加新版本中不存在的新项
                                    merged_config[key] = old_config[key].copy()
                                    sensitive_children = nested_sensitive_keys[key]
                                    
                                    for sub_key, sub_value in new_config[key].items():
                                        if sub_key not in old_config[key]:
                                            # 如果是敏感配置项的子项，跳过
                                            if sub_key in sensitive_children:
                                                print(f"     🔒 跳过敏感配置项 '{key}.{sub_key}' (保留用户原有配置)")
                                                continue
                                            merged_config[key][sub_key] = sub_value
                                            print(f"     ➕ 添加新配置项 '{key}.{sub_key}': {sub_value}")
                                    
                                    print(f"   🔒 完整保留敏感配置项 '{key}': llm, vlm等API配置")
                                else:
                                    # 普通配置的深度合并
                                    merged_config[key] = old_config[key].copy()
                                    for sub_key, sub_value in new_config[key].items():
                                        if sub_key not in old_config[key]:
                                            merged_config[key][sub_key] = sub_value
                                            print(f"     ➕ 添加新配置项 '{key}.{sub_key}': {sub_value}")
                                    print(f"   🔀 合并配置项 '{key}': 保留用户原有配置 + 添加新版本新增项")
                            else:
                                merged_config[key] = old_config[key]  # 使用旧版本的用户配置
                                print(f"   📋 保留用户配置项 '{key}'")
                        else:
                            # 新版本没有这个配置项，直接使用旧版本的
                            merged_config[key] = old_config[key]
                            print(f"   ➕ 添加用户配置项 '{key}'")
                
                # 处理配置结构迁移：将旧版本的paths配置迁移到新版本的storage配置
                if 'paths' in old_config and 'storage' in new_config:
                    print("   🔄 检测到配置结构变化：paths -> storage")
                    if isinstance(old_config['paths'], dict) and isinstance(new_config['storage'], dict):
                        # 将旧版本的paths配置迁移到storage配置中，优先使用旧配置的值
                        for key, value in old_config['paths'].items():
                            merged_config['storage'][key] = value
                            print(f"     📦 迁移配置项 storage.{key}: {value}")
                        print("   ✅ 配置结构迁移完成")
                
                # 确保版本号使用新版本的
                if 'app' in new_config and 'version' in new_config['app']:
                    merged_config['app']['version'] = new_config['app']['version']
                    print(f"   🏷️  更新版本号: {new_config['app']['version']}")
            
            # 写入合并后的配置
            with open(new_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(merged_config, f, default_flow_style=False, allow_unicode=True)
                
            print(f"✅ 配置文件合并完成: {new_config_path}")
            print(f"   最终配置项数量: {len(merged_config)}")
            
            return {
                'success': True,
                'message': f'配置文件合并完成，共{len(merged_config)}个配置项',
                'debug_info': f'合并了{len(merged_config)}个配置项'
            }
            
        except Exception as e:
            print(f"❌ 配置文件合并失败: {str(e)}")
            import traceback
            print(f"   错误详情: {traceback.format_exc()}")
            # 如果合并失败，使用新版本的配置
            return {
                'success': False,
                'error': str(e),
                'message': f'配置文件合并失败: {str(e)}',
                'debug_info': traceback.format_exc()
            }
    
    def start_ai_nas(self) -> Dict[str, Any]:
        """
        启动AI-NAS（智能处理systemd服务）
        
        Returns:
            启动结果
        """
        try:
            # 首先尝试重启systemd服务（如果存在）
            if self._restart_systemd_service():
                return {
                    'success': True,
                    'message': 'AI-NAS已通过systemd服务启动'
                }
            
            # 如果systemd服务不存在或重启失败，使用传统方式启动
            # 优先使用quick_start.sh脚本启动（推荐方式）
            quick_start_script = self.ai_nas_root / "quick_start.sh"
            if quick_start_script.exists():
                print("📋 使用quick_start.sh脚本启动AI-NAS...")
                subprocess.Popen([
                    'bash', str(quick_start_script)
                ], cwd=str(self.ai_nas_root))
                
                return {
                    'success': True,
                    'message': 'AI-NAS已通过quick_start.sh脚本启动'
                }
            
            # 备选方案1：尝试启动桌面应用
            desktop_script = self.ai_nas_root / "desktop_app.py"
            if desktop_script.exists():
                print("📋 启动AI-NAS桌面应用...")
                subprocess.Popen([
                    'python', str(desktop_script)
                ], cwd=str(self.ai_nas_root))
                
                return {
                    'success': True,
                    'message': 'AI-NAS桌面应用已启动'
                }
            
            # 备选方案2：尝试启动Web服务（使用正确的模块路径）
            # 从环境变量读取端口，默认为8000
            import os
            ai_nas_port = os.getenv('AI_NAS_PORT', '8000')
            print(f"📋 启动AI-NAS Web服务（端口: {ai_nas_port}）...")
            subprocess.Popen([
                'python', '-m', 'uvicorn', 'main:app', '--host', '0.0.0.0', '--port', ai_nas_port
            ], cwd=str(self.ai_nas_root))
            
            return {
                'success': True,
                'message': 'AI-NAS Web服务已启动'
            }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'启动失败: {str(e)}'
            }
    
    def rollback_to_backup(self, version: str) -> Dict[str, Any]:
        """
        回滚到指定版本
        
        Args:
            version: 要回滚的版本
            
        Returns:
            回滚结果
        """
        try:
            backup_path = config.get_backup_path(version)
            if not backup_path.exists():
                return {
                    'success': False,
                    'error': '备份不存在',
                    'message': f'版本 {version} 的备份不存在'
                }
            
            # 停止当前进程
            stop_result = self.stop_ai_nas_processes()
            if not stop_result['success']:
                return stop_result
            
            # 删除当前版本
            for item in self.ai_nas_root.iterdir():
                if item.name != 'upgrade':  # 保留upgrade目录
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
            
            # 恢复备份
            for item in backup_path.iterdir():
                dest_path = self.ai_nas_root / item.name
                if item.is_dir():
                    shutil.copytree(item, dest_path)
                else:
                    shutil.copy2(item, dest_path)
            
            # 设置关键脚本的执行权限
            self._set_executable_permissions()
            
            return {
                'success': True,
                'message': f'已回滚到版本 {version}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'回滚失败: {str(e)}'
            }
    
    def _is_protected_file(self, file_path: Path) -> bool:
        """
        检查文件是否需要保护
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否需要保护
        """
        # 检查是否是保留文件
        if file_path.name in self.preserve_files:
            return True
        
        # 检查是否匹配排除模式
        import fnmatch
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(file_path.name, pattern):
                return True
        
        # 检查是否是配置合并文件（会被智能合并，不是完全保护）
        if file_path.name in self.merge_config_files:
            return False  # 这些文件会被合并，不是完全跳过
        
        return False
    
    def analyze_local_data(self) -> Dict[str, Any]:
        """
        分析AI-NAS项目中的本地数据，确定需要保护的内容
        
        Returns:
            分析结果
        """
        try:
            result = {
                'protected_directories': [],
                'protected_files': [],
                'merge_config_files': [],
                'total_size': 0
            }
            
            # 分析受保护的目录
            print("🔍 AI-NAS 本地数据保护分析")
            print("=" * 60)
            print("\n📁 受保护的目录分析:")
            for dir_name in self.protected_directories:
                dir_path = self.ai_nas_root / dir_name
                if dir_path.exists() and dir_path.is_dir():
                    size = sum(f.stat().st_size for f in dir_path.rglob('*') if f.is_file())
                    result['protected_directories'].append({
                        'name': dir_name,
                        'path': str(dir_path),
                        'size': size,
                        'file_count': len(list(dir_path.rglob('*')))
                    })
                    result['total_size'] += size
                    print(f"  ✅ {dir_name}/ - {size:,} bytes - 需要保护")
                else:
                    print(f"  ❌ {dir_name}/ - 不存在")
            
            # 分析需要完全保留的文件
            print("\n📄 需要保留的文件分析:")
            for file_name in self.preserve_files:
                file_path = self.ai_nas_root / file_name
                if file_path.exists() and file_path.is_file():
                    size = file_path.stat().st_size
                    result['protected_files'].append({
                        'name': file_name,
                        'path': str(file_path),
                        'size': size
                    })
                    result['total_size'] += size
                    print(f"  🔒 {file_name} - {size:,} bytes")
                else:
                    print(f"  ❌ {file_name} - 不存在")
            
            # 分析需要智能合并的配置文件
            print("\n⚙️ 需要智能合并的配置文件:")
            for file_name in self.merge_config_files:
                file_path = self.ai_nas_root / file_name
                if file_path.exists() and file_path.is_file():
                    size = file_path.stat().st_size
                    result['merge_config_files'].append({
                        'name': file_name,
                        'path': str(file_path),
                        'size': size
                    })
                    print(f"  🔀 {file_name} - {size:,} bytes - 需要智能合并")
                    
                    # 如果是 config.yaml，分析保护键
                    if file_name == 'config.yaml':
                        try:
                            import yaml
                            with open(file_path, 'r', encoding='utf-8') as f:
                                config_data = yaml.safe_load(f) or {}
                            print(f"    需要保护的配置键: {', '.join(self.protected_config_keys)}")
                        except Exception as e:
                            print(f"    ⚠️  读取配置失败: {e}")
                else:
                    print(f"  ❌ {file_name} - 不存在")
            
            # 总结
            print("\n📊 保护统计:")
            print(f"  受保护目录数: {len(result['protected_directories'])}")
            print(f"  保留文件数: {len(result['protected_files'])}")
            print(f"  合并配置文件数: {len(result['merge_config_files'])}")
            print(f"  总保护大小: {result['total_size']:,} bytes ({result['total_size'] / 1024 / 1024:.2f} MB)")
            
            print("\n🛡️ 保护建议:")
            print("  1. 完全排除的目录:")
            for dir_info in result['protected_directories']:
                print(f"     - {dir_info['name']}/")
            print("  2. 需要智能合并的文件:")
            for file_info in result['merge_config_files']:
                print(f"     - {file_info['name']} (保留用户配置的关键部分)")
            print("  3. 需要完全保留的文件:")
            for file_info in result['protected_files']:
                print(f"     - {file_info['name']}")
            
            result['success'] = True
            result['message'] = '本地数据分析完成'
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'本地数据分析失败: {str(e)}'
            }
    
    def _set_executable_permissions(self):
        """
        设置关键脚本的执行权限
        解决用户服务权限问题
        """
        try:
            import os
            import stat
            
            # 需要设置执行权限的关键文件
            executable_files = [
                'quick_start.sh',
                'start.sh',
                'desktop_app.py',
                'main.py',
                'install.sh',
                'uninstall.sh',
                'migrate.py'
            ]
            
            print("🔧 设置关键脚本的执行权限...")
            
            for filename in executable_files:
                file_path = Path(self.ai_nas_root) / filename
                if file_path.exists():
                    try:
                        # 获取当前权限
                        current_mode = file_path.stat().st_mode
                        # 添加执行权限 (用户、组、其他)
                        new_mode = current_mode | stat.S_IEXEC | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                        file_path.chmod(new_mode)
                        print(f"   ✅ 设置执行权限: {filename}")
                    except Exception as e:
                        print(f"   ⚠️  设置权限失败 {filename}: {e}")
                else:
                    print(f"   ℹ️  文件不存在: {filename}")
            
            # 特别处理venv目录下的Python可执行文件
            venv_bin_dir = Path(self.ai_nas_root) / "venv" / "bin"
            if venv_bin_dir.exists():
                print("🔧 设置venv/bin目录执行权限...")
                try:
                    # 设置venv/bin目录权限
                    venv_bin_dir.chmod(0o755)
                    
                    # 设置venv/bin下所有文件的执行权限
                    for file_path in venv_bin_dir.iterdir():
                        if file_path.is_file():
                            file_path.chmod(0o755)
                    
                    print("   ✅ venv/bin权限设置完成")
                except Exception as e:
                    print(f"   ⚠️  venv/bin权限设置失败: {e}")
            
            print("✅ 权限设置完成")
            
        except Exception as e:
            print(f"⚠️  权限设置过程中出现错误: {e}")
    
    def run_database_migrations(self) -> Dict[str, Any]:
        """
        执行数据库迁移
        
        Returns:
            迁移结果
        """
        try:
            print("🔄 开始执行数据库迁移...")
            
            # 1. 执行核心数据库迁移（Alembic）
            alembic_result = self._run_alembic_migration()
            
            # 2. 执行模块数据库迁移
            module_migration_result = self._run_module_migrations()
            
            # 判断整体迁移是否成功
            overall_success = (
                alembic_result.get('status') in ['success', 'skipped'] and
                module_migration_result.get('status') in ['completed', 'skipped']
            )
            
            return {
                'success': overall_success,
                'message': '数据库迁移完成' if overall_success else '数据库迁移部分失败',
                'status': 'success' if overall_success else 'partial_failure',
                'alembic_status': alembic_result.get('status', 'unknown'),
                'module_migration_status': module_migration_result.get('status', 'unknown'),
                'details': {
                    'alembic': alembic_result,
                    'module_migrations': module_migration_result
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'数据库迁移失败: {str(e)}',
                'status': 'error'
            }
    
    def _run_alembic_migration(self) -> Dict[str, Any]:
        """
        执行Alembic核心数据库迁移
        
        Returns:
            迁移结果
        """
        try:
            print("📋 检查Alembic迁移...")
            
            # 检查alembic.ini是否存在
            alembic_ini = self.ai_nas_root / "alembic.ini"
            if not alembic_ini.exists():
                print("   ⏭️  alembic.ini不存在，跳过Alembic迁移")
                return {'status': 'skipped', 'message': 'alembic.ini不存在'}
            
            # 检查alembic目录是否存在
            alembic_dir = self.ai_nas_root / "alembic"
            if not alembic_dir.exists():
                print("   ⏭️  alembic目录不存在，跳过Alembic迁移")
                return {'status': 'skipped', 'message': 'alembic目录不存在'}
            
            print("   🔄 执行Alembic迁移...")
            
            # 使用虚拟环境中的Python执行alembic
            venv_python = self.ai_nas_root / "venv" / "bin" / "python"
            python_cmd = str(venv_python) if venv_python.exists() else "python3"
            
            # 执行alembic升级
            result = subprocess.run([
                python_cmd, '-m', 'alembic', 'upgrade', 'head'
            ], cwd=str(self.ai_nas_root), capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print("   ✅ Alembic迁移完成")
                return {'status': 'success', 'message': 'Alembic迁移完成'}
            else:
                print(f"   ❌ Alembic迁移失败: {result.stderr}")
                return {'status': 'failed', 'message': f'Alembic迁移失败: {result.stderr}'}
                
        except subprocess.TimeoutExpired:
            print("   ⏰ Alembic迁移超时")
            return {'status': 'timeout', 'message': 'Alembic迁移超时'}
        except Exception as e:
            print(f"   ❌ Alembic迁移异常: {str(e)}")
            return {'status': 'error', 'message': f'Alembic迁移异常: {str(e)}'}
    
    def _run_module_migrations(self) -> Dict[str, Any]:
        """
        执行模块数据库迁移
        
        Returns:
            迁移结果
        """
        try:
            print("📋 检查模块数据库迁移...")
            
            # 定义需要执行的迁移脚本
            migration_scripts = [
                'scripts/migrate_smart_chat_document_references.py',
                # 可以添加更多迁移脚本
            ]
            
            migration_results = []
            success_count = 0
            
            for script_path in migration_scripts:
                script_file = self.ai_nas_root / script_path
                if script_file.exists():
                    print(f"   🔄 执行迁移脚本: {script_path}")
                    
                    # 使用虚拟环境中的Python执行
                    venv_python = self.ai_nas_root / "venv" / "bin" / "python"
                    python_cmd = str(venv_python) if venv_python.exists() else "python3"
                    
                    try:
                        result = subprocess.run([
                            python_cmd, str(script_file)
                        ], cwd=str(self.ai_nas_root), capture_output=True, text=True, timeout=120)
                        
                        if result.returncode == 0:
                            migration_results.append(f"✅ {script_path}: 成功")
                            success_count += 1
                            print(f"   ✅ {script_path}: 迁移成功")
                        else:
                            migration_results.append(f"❌ {script_path}: 失败 - {result.stderr}")
                            print(f"   ❌ {script_path}: 迁移失败 - {result.stderr}")
                            
                    except subprocess.TimeoutExpired:
                        migration_results.append(f"⏰ {script_path}: 超时")
                        print(f"   ⏰ {script_path}: 迁移超时")
                    except Exception as e:
                        migration_results.append(f"❌ {script_path}: 异常 - {str(e)}")
                        print(f"   ❌ {script_path}: 迁移异常 - {str(e)}")
                        
                else:
                    migration_results.append(f"⏭️ {script_path}: 不存在，跳过")
                    print(f"   ⏭️ {script_path}: 不存在，跳过")
            
            # 判断整体结果
            if success_count == len([s for s in migration_scripts if (self.ai_nas_root / s).exists()]):
                status = 'completed'
                message = f'模块迁移完成，成功执行 {success_count} 个脚本'
            elif success_count > 0:
                status = 'partial'
                message = f'模块迁移部分完成，成功 {success_count} 个，失败 {len(migration_results) - success_count} 个'
            else:
                status = 'failed'
                message = '模块迁移失败'
            
            print(f"   📊 模块迁移结果: {message}")
            
            return {
                'status': status,
                'message': message,
                'success_count': success_count,
                'total_count': len(migration_results),
                'details': migration_results
            }
            
        except Exception as e:
            print(f"   ❌ 模块迁移异常: {str(e)}")
            return {'status': 'error', 'message': f'模块迁移异常: {str(e)}'}
