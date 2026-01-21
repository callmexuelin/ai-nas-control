#!/usr/bin/env python3
"""
AI-NAS 监控模块测试脚本
"""

import sys
import time
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from ai_nas_control.modules.monitor import MonitorManager, MonitorConfig

def test_monitor_module():
    """测试监控模块"""
    print("🚀 开始测试AI-NAS监控模块...")
    
    # 测试配置
    print("\n📋 测试配置管理...")
    config = MonitorConfig()
    print(f"模块名称: {config.module_name}")
    print(f"模块版本: {config.module_version}")
    print(f"监控端口: {config.monitor_service_port}")
    print(f"采集间隔: {config.collection_intervals}")
    
    # 测试监控管理器
    print("\n🔧 测试监控管理器...")
    monitor_manager = MonitorManager()
    
    # 获取收集器状态
    print("\n📊 收集器状态:")
    collectors_status = monitor_manager.get_collector_status()
    for name, status in collectors_status.items():
        print(f"  {name}: {status['description']} (启用: {status['enabled']})")
    
    # 启动监控
    print("\n▶️ 启动监控服务...")
    monitor_manager.start()
    
    # 等待数据收集
    print("\n⏳ 等待数据收集...")
    time.sleep(10)
    
    # 获取当前数据
    print("\n📈 获取当前监控数据:")
    current_data = monitor_manager.get_current_data()
    
    for collector_name, data in current_data.items():
        if data and 'error' not in data:
            print(f"\n  {collector_name.upper()}:")
            if collector_name == 'cpu' and 'cpu_percent' in data:
                print(f"    CPU使用率: {data['cpu_percent']}%")
            elif collector_name == 'memory' and 'virtual_memory' in data:
                vm = data['virtual_memory']
                print(f"    内存使用率: {vm['percent']}%")
                print(f"    可用内存: {vm['available_gb']} GB")
            elif collector_name == 'disk' and 'root_disk' in data:
                disk = data['root_disk']
                print(f"    磁盘使用率: {disk['percent']}%")
                print(f"    可用空间: {disk['free_gb']} GB")
            elif collector_name == 'system' and 'uptime_hours' in data:
                print(f"    系统运行时间: {data['uptime_hours']:.1f} 小时")
        else:
            print(f"  {collector_name}: 数据收集失败")
    
    # 获取系统摘要
    print("\n📋 系统摘要:")
    summary = monitor_manager.get_system_summary()
    print(f"  状态: {summary['status']}")
    print(f"  收集器数量: {summary['collectors']}")
    print(f"  活跃收集器: {summary['active_collectors']}")
    print(f"  数据点数量: {summary['data_points']}")
    
    # 停止监控
    print("\n⏹️ 停止监控服务...")
    monitor_manager.stop()
    
    print("\n✅ 监控模块测试完成!")

if __name__ == "__main__":
    test_monitor_module()
