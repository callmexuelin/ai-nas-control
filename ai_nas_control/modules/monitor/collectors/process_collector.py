"""
进程资源数据收集器
"""

import psutil
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class ProcessCollector(BaseCollector):
    """进程资源收集器"""
    
    def __init__(self):
        super().__init__(
            name="process",
            description="进程状态和资源使用收集器"
        )
        self._target_processes = ['ai-nas', 'python', 'desktop_app.py']
    
    def collect(self) -> Dict[str, Any]:
        """收集进程数据"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # 获取所有进程
            processes = []
            target_processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status']):
                try:
                    proc_info = proc.info
                    processes.append(proc_info)
                    
                    # 检查是否是目标进程
                    if any(target in proc_info['name'].lower() for target in self._target_processes):
                        target_processes.append(proc_info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # 进程统计
            process_stats = {
                'total_processes': len(processes),
                'running': len([p for p in processes if p['status'] == 'running']),
                'sleeping': len([p for p in processes if p['status'] == 'sleeping']),
                'zombie': len([p for p in processes if p['status'] == 'zombie']),
                'stopped': len([p for p in processes if p['status'] == 'stopped']),
            }
            
            # 按CPU使用率排序的前10个进程
            top_cpu_processes = sorted(
                [p for p in processes if p['cpu_percent'] is not None],
                key=lambda x: x['cpu_percent'],
                reverse=True
            )[:10]
            
            # 按内存使用率排序的前10个进程
            top_memory_processes = sorted(
                [p for p in processes if p['memory_percent'] is not None],
                key=lambda x: x['memory_percent'],
                reverse=True
            )[:10]
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'process_stats': process_stats,
                'target_processes': target_processes,
                'top_cpu_processes': top_cpu_processes,
                'top_memory_processes': top_memory_processes,
            }
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
            }
    
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        return [
            'process_stats.total_processes',
            'process_stats.running',
            'process_stats.sleeping',
            'process_stats.zombie',
            'process_stats.stopped',
            'target_processes',
            'top_cpu_processes',
            'top_memory_processes',
        ]
    
    def set_target_processes(self, processes: List[str]):
        """设置要监控的目标进程列表"""
        self._target_processes = processes
