"""
网络资源数据收集器 - 简化版（仅获取IP地址）
"""

import socket
import psutil
from datetime import datetime
from typing import Dict, Any, List
from .base_collector import BaseCollector

class NetworkCollector(BaseCollector):
    """网络资源收集器 - 简化版"""
    
    def __init__(self):
        super().__init__(
            name="network",
            description="网络IP地址收集器"
        )
    
    def collect(self) -> Dict[str, Any]:
        """收集网络IP地址信息"""
        try:
            self.last_collection_time = datetime.now()
            self.collection_count += 1
            
            # 获取本机IP地址
            local_ip = self._get_local_ip()
            
            # 获取网络接口信息
            interfaces = psutil.net_if_addrs()
            interface_info = {}
            for interface, addresses in interfaces.items():
                interface_info[interface] = []
                for addr in addresses:
                    if addr.family == socket.AF_INET:  # 只获取IPv4地址
                        interface_info[interface].append({
                            'address': addr.address,
                            'netmask': addr.netmask,
                            'broadcast': addr.broadcast,
                        })
            
            return {
                'timestamp': self.last_collection_time.isoformat(),
                'local_ip': local_ip,
                'interfaces': interface_info,
            }
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'local_ip': '127.0.0.1',
            }
    
    def _get_local_ip(self) -> str:
        """获取本机IP地址"""
        try:
            # 创建一个socket连接来获取本机IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def get_metrics(self) -> List[str]:
        """获取支持的指标列表"""
        return [
            'local_ip',
            'interfaces',
        ]
