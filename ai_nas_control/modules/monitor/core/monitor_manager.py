"""
监控管理器 - 统一管理所有数据收集器和数据存储
"""

import asyncio
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
from collections import deque
import threading
import time

from .config import config
from ..collectors.system_collector import SystemCollector
from ..collectors.cpu_collector import CPUCollector
from ..collectors.memory_collector import MemoryCollector
from ..collectors.disk_collector import DiskCollector
from ..collectors.network_collector import NetworkCollector
from ..collectors.process_collector import ProcessCollector

class MonitorManager:
    """监控管理器"""
    
    def __init__(self):
        self.config = config
        self.collectors = {}
        self.data_cache = {}  # 实时数据缓存
        self.running = False
        self.collection_tasks = {}
        self._lock = threading.Lock()
        
        # 初始化数据收集器
        self._init_collectors()
        
        # 初始化数据存储
        self._init_storage()
    
    def _init_collectors(self):
        """初始化数据收集器"""
        self.collectors = {
            'system': SystemCollector(),
            'cpu': CPUCollector(),
            'memory': MemoryCollector(),
            'disk': DiskCollector(),
            'network': NetworkCollector(),
            'process': ProcessCollector(),
        }
        
        # 初始化数据缓存
        for collector_name in self.collectors.keys():
            self.data_cache[collector_name] = deque(maxlen=self.config.max_data_points)
    
    def _init_storage(self):
        """初始化数据存储"""
        # 创建SQLite数据库
        self.db_path = self.config.data_dir / "monitor_data.db"
        self._create_tables()
    
    def _create_tables(self):
        """创建数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建监控数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitor_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                collector_name TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                data TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_collector_timestamp 
            ON monitor_data(collector_name, timestamp)
        ''')
        
        conn.commit()
        conn.close()
    
    def start(self):
        """启动监控管理器"""
        if self.running:
            return
        
        self.running = True
        
        # 为每个收集器启动数据收集任务
        for collector_name, collector in self.collectors.items():
            if collector.is_enabled():
                interval = self.config.get_collection_interval(collector_name)
                task = threading.Thread(
                    target=self._collection_worker,
                    args=(collector_name, collector, interval),
                    daemon=True
                )
                task.start()
                self.collection_tasks[collector_name] = task
        
        print(f"监控管理器已启动，管理 {len(self.collectors)} 个数据收集器")
    
    def stop(self):
        """停止监控管理器"""
        self.running = False
        
        # 等待所有收集任务完成
        for task in self.collection_tasks.values():
            if task.is_alive():
                task.join(timeout=5)
        
        self.collection_tasks.clear()
        print("监控管理器已停止")
    
    def _collection_worker(self, collector_name: str, collector, interval: int):
        """数据收集工作线程"""
        while self.running:
            try:
                # 收集数据
                data = collector.collect()
                
                # 存储到缓存
                with self._lock:
                    self.data_cache[collector_name].append(data)
                
                # 存储到数据库
                self._store_data(collector_name, data)
                
                # 清理过期数据
                self._cleanup_old_data()
                
            except Exception as e:
                print(f"收集器 {collector_name} 数据收集失败: {e}")
            
            # 等待下次收集
            time.sleep(interval)
    
    def _store_data(self, collector_name: str, data: Dict[str, Any]):
        """存储数据到数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO monitor_data (collector_name, timestamp, data)
                VALUES (?, ?, ?)
            ''', (collector_name, data.get('timestamp', ''), json.dumps(data)))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"存储数据失败: {e}")
    
    def _cleanup_old_data(self):
        """清理过期数据"""
        try:
            # 清理超过保留时间的数据
            cutoff_time = datetime.now() - timedelta(days=self.config.data_retention_days)
            cutoff_str = cutoff_time.isoformat()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM monitor_data 
                WHERE timestamp < ?
            ''', (cutoff_str,))
            
            deleted_count = cursor.rowcount
            conn.commit()
            conn.close()
            
            if deleted_count > 0:
                print(f"清理了 {deleted_count} 条过期数据")
                
        except Exception as e:
            print(f"清理过期数据失败: {e}")
    
    def get_current_data(self, collector_name: Optional[str] = None) -> Dict[str, Any]:
        """获取当前监控数据"""
        with self._lock:
            if collector_name:
                if collector_name in self.data_cache:
                    latest_data = list(self.data_cache[collector_name])[-1] if self.data_cache[collector_name] else None
                    return {collector_name: latest_data}
                else:
                    return {}
            else:
                # 返回所有收集器的当前数据
                result = {}
                for name, cache in self.data_cache.items():
                    latest_data = list(cache)[-1] if cache else None
                    result[name] = latest_data
                return result
    
    def get_historical_data(self, collector_name: str, hours: int = 24) -> List[Dict[str, Any]]:
        """获取历史监控数据"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            cutoff_str = cutoff_time.isoformat()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT timestamp, data FROM monitor_data
                WHERE collector_name = ? AND timestamp >= ?
                ORDER BY timestamp ASC
            ''', (collector_name, cutoff_str))
            
            results = []
            for row in cursor.fetchall():
                data = json.loads(row[1])
                results.append(data)
            
            conn.close()
            return results
            
        except Exception as e:
            print(f"获取历史数据失败: {e}")
            return []
    
    def get_collector_status(self) -> Dict[str, Any]:
        """获取所有收集器状态"""
        status = {}
        for name, collector in self.collectors.items():
            status[name] = collector.get_status()
        return status
    
    def enable_collector(self, collector_name: str):
        """启用指定收集器"""
        if collector_name in self.collectors:
            self.collectors[collector_name].enable()
            if self.running and collector_name not in self.collection_tasks:
                # 启动收集任务
                collector = self.collectors[collector_name]
                interval = self.config.get_collection_interval(collector_name)
                task = threading.Thread(
                    target=self._collection_worker,
                    args=(collector_name, collector, interval),
                    daemon=True
                )
                task.start()
                self.collection_tasks[collector_name] = task
    
    def disable_collector(self, collector_name: str):
        """禁用指定收集器"""
        if collector_name in self.collectors:
            self.collectors[collector_name].disable()
            if collector_name in self.collection_tasks:
                # 停止收集任务
                task = self.collection_tasks[collector_name]
                if task.is_alive():
                    task.join(timeout=5)
                del self.collection_tasks[collector_name]
    
    def get_system_summary(self) -> Dict[str, Any]:
        """获取系统概览摘要"""
        current_data = self.get_current_data()
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'status': 'running' if self.running else 'stopped',
            'collectors': len(self.collectors),
            'active_collectors': len([c for c in self.collectors.values() if c.is_enabled()]),
            'data_points': sum(len(cache) for cache in self.data_cache.values()),
        }
        
        # 添加关键指标
        if 'cpu' in current_data and current_data['cpu']:
            summary['cpu_usage'] = current_data['cpu'].get('cpu_percent', 0)
        
        if 'memory' in current_data and current_data['memory']:
            vm = current_data['memory'].get('virtual_memory', {})
            summary['memory_usage'] = vm.get('percent', 0)
        
        if 'disk' in current_data and current_data['disk']:
            disk = current_data['disk'].get('root_disk', {})
            summary['disk_usage'] = disk.get('percent', 0)
        
        return summary
