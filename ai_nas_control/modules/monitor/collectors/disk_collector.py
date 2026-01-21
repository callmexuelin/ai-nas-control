"""
磁盘资源数据收集器
"""

import psutil
import shutil
import subprocess
import re
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class DiskCollector(BaseCollector):
    """磁盘资源收集器"""
    
    def __init__(self):
        super().__init__(
            name="disk",
            description="磁盘使用情况和IO统计收集器"
        )
        self._last_io_counters = None
    
    def _is_important_partition(self, partition) -> bool:
        """判断分区是否为重要分区（需要监控的分区）"""
        mountpoint = partition.mountpoint
        device = partition.device
        fstype = partition.fstype
        
        # 排除虚拟文件系统
        exclude_fstypes = [
            'tmpfs', 'devtmpfs', 'proc', 'sysfs', 'cgroup', 'cgroup2',
            'pstore', 'debugfs', 'tracefs', 'securityfs', 'mqueue',
            'configfs', 'fusectl', 'hugetlbfs', 'bpf'
        ]
        if fstype in exclude_fstypes:
            return False
        
        # 排除loop设备（snap包）
        if device.startswith('/dev/loop'):
            return False
        
        # 排除特殊挂载点
        exclude_mountpoints = [
            '/dev', '/proc', '/sys', '/tmp', '/run', '/dev/shm',
            '/sys/fs/cgroup', '/run/user'
        ]
        if mountpoint in exclude_mountpoints:
            return False
        
        # 排除snap挂载点
        if mountpoint.startswith('/snap/'):
            return False
        
        # 排除用户运行时目录
        if mountpoint.startswith('/run/user/'):
            return False
        
        return True
    
    def _is_important_partition_by_mountpoint(self, mountpoint: str, filesystem: str) -> bool:
        """根据挂载点和文件系统判断是否为重要分区"""
        # 排除虚拟文件系统
        if filesystem.startswith('tmpfs') or filesystem.startswith('devtmpfs'):
            return False
        
        # 排除loop设备（snap包）
        if filesystem.startswith('/dev/loop'):
            return False
        
        # 排除特殊挂载点
        exclude_mountpoints = [
            '/dev', '/proc', '/sys', '/tmp', '/run', '/dev/shm',
            '/sys/fs/cgroup', '/run/user', '/boot/efi'  # 排除EFI启动分区
        ]
        if mountpoint in exclude_mountpoints:
            return False
        
        # 排除snap挂载点
        if mountpoint.startswith('/snap/'):
            return False
        
        # 排除用户运行时目录
        if mountpoint.startswith('/run/user/'):
            return False
        
        # 排除其他启动相关分区
        if mountpoint.startswith('/boot'):
            return False
        
        return True
    
    def _get_df_data(self) -> List[Dict[str, Any]]:
        """使用df命令获取磁盘使用情况"""
        try:
            # 执行df -h命令
            result = subprocess.run(['df', '-h'], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                return []
            
            df_data = []
            lines = result.stdout.strip().split('\n')[1:]  # 跳过标题行
            
            for line in lines:
                parts = line.split()
                if len(parts) >= 6:
                    # 解析df输出: Filesystem Size Used Avail Use% Mounted_on
                    filesystem = parts[0]
                    size_str = parts[1]
                    used_str = parts[2]
                    avail_str = parts[3]
                    use_percent_str = parts[4]
                    mountpoint = parts[5]
                    
                    # 解析使用率百分比
                    use_percent = float(use_percent_str.rstrip('%'))
                    
                    # 解析大小（转换为GB）
                    size_gb = self._parse_size_to_gb(size_str)
                    used_gb = self._parse_size_to_gb(used_str)
                    avail_gb = self._parse_size_to_gb(avail_str)
                    
                    df_data.append({
                        'filesystem': filesystem,
                        'mountpoint': mountpoint,
                        'size_gb': size_gb,
                        'used_gb': used_gb,
                        'avail_gb': avail_gb,
                        'use_percent': use_percent
                    })
            
            return df_data
        except Exception as e:
            print(f"获取df数据失败: {e}")
            return []
    
    def _parse_size_to_gb(self, size_str: str) -> float:
        """将df的大小字符串转换为GB"""
        size_str = size_str.upper()
        if size_str.endswith('T'):
            return float(size_str[:-1]) * 1024
        elif size_str.endswith('G'):
            return float(size_str[:-1])
        elif size_str.endswith('M'):
            return float(size_str[:-1]) / 1024
        elif size_str.endswith('K'):
            return float(size_str[:-1]) / (1024 * 1024)
        else:
            return float(size_str) / (1024 * 1024 * 1024)  # 假设是字节
    
    def collect(self) -> Dict[str, Any]:
        """收集磁盘数据"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # 使用df命令获取磁盘使用情况
            df_data = self._get_df_data()
            
            # 磁盘使用情况（根目录）
            disk_usage = shutil.disk_usage('/')
            
            # 处理df数据
            partitions = []
            important_partitions = []
            total_capacity = 0
            total_used = 0
            
            for df_item in df_data:
                mountpoint = df_item['mountpoint']
                filesystem = df_item['filesystem']
                
                # 检查是否为重要分区
                if self._is_important_partition_by_mountpoint(mountpoint, filesystem):
                    partition_info = {
                        'device': filesystem,
                        'mountpoint': mountpoint,
                        'fstype': 'unknown',  # df命令不提供文件系统类型
                        'total_gb': round(df_item['size_gb'], 2),
                        'used_gb': round(df_item['used_gb'], 2),
                        'free_gb': round(df_item['avail_gb'], 2),
                        'percent': round(df_item['use_percent'], 2),
                    }
                    important_partitions.append(partition_info)
                    total_capacity += partition_info['total_gb']
                    total_used += partition_info['used_gb']
                    # 只将重要分区添加到partitions列表中
                    partitions.append(partition_info)
            
            # 计算综合磁盘使用率（按容量加权，使用df命令的利用率）
            overall_usage_percent = 0
            if total_capacity > 0:
                # 使用df命令显示的利用率进行加权计算
                weighted_sum = 0
                for partition in important_partitions:
                    weight = partition['total_gb'] / total_capacity
                    weighted_sum += partition['percent'] * weight
                overall_usage_percent = round(weighted_sum, 2)
            
            # 磁盘IO统计
            io_counters = psutil.disk_io_counters(perdisk=True)
            io_stats = {}
            
            if self._last_io_counters:
                # 计算IO速率
                time_diff = (self.last_collection_time - self.last_collection_time).total_seconds()
                if time_diff > 0:
                    for device, current in io_counters.items():
                        if device in self._last_io_counters:
                            last = self._last_io_counters[device]
                            io_stats[device] = {
                                'read_bytes_per_sec': round((current.read_bytes - last.read_bytes) / time_diff, 2),
                                'write_bytes_per_sec': round((current.write_bytes - last.write_bytes) / time_diff, 2),
                                'read_count_per_sec': round((current.read_count - last.read_count) / time_diff, 2),
                                'write_count_per_sec': round((current.write_count - last.write_count) / time_diff, 2),
                            }
            
            self._last_io_counters = io_counters
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'root_disk': {
                    'total_gb': round(disk_usage.total / (1024**3), 2),
                    'used_gb': round(disk_usage.used / (1024**3), 2),
                    'free_gb': round(disk_usage.free / (1024**3), 2),
                    'percent': round((disk_usage.used / disk_usage.total) * 100, 2),
                },
                'overall_disk': {
                    'total_gb': round(total_capacity, 2),
                    'used_gb': round(total_used, 2),
                    'free_gb': round(total_capacity - total_used, 2),
                    'percent': overall_usage_percent,
                    'important_partitions_count': len(important_partitions),
                },
                'partitions': partitions,
                'important_partitions': important_partitions,
                'io_stats': io_stats,
            }
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
            }
    
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        return [
            'root_disk.total_gb',
            'root_disk.used_gb',
            'root_disk.free_gb',
            'root_disk.percent',
            'overall_disk.total_gb',
            'overall_disk.used_gb',
            'overall_disk.free_gb',
            'overall_disk.percent',
            'overall_disk.important_partitions_count',
            'partitions',
            'important_partitions',
            'io_stats',
        ]
