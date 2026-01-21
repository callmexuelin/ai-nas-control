"""
监控模块API接口
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from ..core.monitor_manager import MonitorManager
from ..core.config import config

# 创建API路由器
router = APIRouter(prefix="/api/monitor", tags=["monitor"])

# 全局监控管理器实例（将在服务器启动时设置）
monitor_manager: MonitorManager = None

def set_monitor_manager(manager: MonitorManager):
    """设置监控管理器实例"""
    global monitor_manager
    monitor_manager = manager

@router.get("/status")
async def get_monitor_status() -> Dict[str, Any]:
    """获取监控系统状态"""
    try:
        summary = monitor_manager.get_system_summary()
        return {
            "success": True,
            "data": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取监控状态失败: {str(e)}")

@router.get("/collectors")
async def get_collectors() -> Dict[str, Any]:
    """获取所有数据收集器状态"""
    try:
        collectors_status = monitor_manager.get_collector_status()
        return {
            "success": True,
            "data": collectors_status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取收集器状态失败: {str(e)}")

@router.get("/data/current")
async def get_current_data(collector: Optional[str] = None) -> Dict[str, Any]:
    """获取当前监控数据"""
    try:
        current_data = monitor_manager.get_current_data(collector)
        return {
            "success": True,
            "data": current_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取当前数据失败: {str(e)}")

@router.get("/data/history")
async def get_historical_data(
    collector: str,
    hours: int = 24
) -> Dict[str, Any]:
    """获取历史监控数据"""
    try:
        if hours > 168:  # 限制最多7天
            hours = 168
        
        historical_data = monitor_manager.get_historical_data(collector, hours)
        return {
            "success": True,
            "data": {
                "collector": collector,
                "hours": hours,
                "data_points": len(historical_data),
                "data": historical_data
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史数据失败: {str(e)}")

@router.post("/collectors/{collector_name}/enable")
async def enable_collector(collector_name: str) -> Dict[str, Any]:
    """启用指定收集器"""
    try:
        monitor_manager.enable_collector(collector_name)
        return {
            "success": True,
            "message": f"收集器 {collector_name} 已启用"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启用收集器失败: {str(e)}")

@router.post("/collectors/{collector_name}/disable")
async def disable_collector(collector_name: str) -> Dict[str, Any]:
    """禁用指定收集器"""
    try:
        monitor_manager.disable_collector(collector_name)
        return {
            "success": True,
            "message": f"收集器 {collector_name} 已禁用"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"禁用收集器失败: {str(e)}")

@router.get("/metrics")
async def get_available_metrics() -> Dict[str, Any]:
    """获取所有可用的监控指标"""
    try:
        metrics = {}
        collectors_status = monitor_manager.get_collector_status()
        
        for collector_name, status in collectors_status.items():
            metrics[collector_name] = status.get('metrics', [])
        
        return {
            "success": True,
            "data": metrics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取指标列表失败: {str(e)}")

@router.get("/config")
async def get_monitor_config() -> Dict[str, Any]:
    """获取监控配置"""
    try:
        config_data = {
            "collection_intervals": config.collection_intervals,
            "thresholds": config.thresholds,
            "data_retention": {
                "hours": config.data_retention_hours,
                "days": config.data_retention_days
            },
            "service": {
                "host": config.monitor_service_host,
                "port": config.monitor_service_port
            }
        }
        
        return {
            "success": True,
            "data": config_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.post("/start")
async def start_monitoring() -> Dict[str, Any]:
    """启动监控服务"""
    try:
        monitor_manager.start()
        return {
            "success": True,
            "message": "监控服务已启动"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动监控服务失败: {str(e)}")

@router.post("/stop")
async def stop_monitoring() -> Dict[str, Any]:
    """停止监控服务"""
    try:
        monitor_manager.stop()
        return {
            "success": True,
            "message": "监控服务已停止"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停止监控服务失败: {str(e)}")

@router.get("/system-info")
async def get_system_info() -> Dict[str, Any]:
    """获取系统信息，包括IP地址"""
    try:
        import socket
        import platform
        
        # 获取本机IP地址
        def get_local_ip():
            try:
                # 创建一个socket连接来获取本机IP
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                ip = s.getsockname()[0]
                s.close()
                return ip
            except:
                return "127.0.0.1"
        
        system_info = {
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "hostname": platform.node(),
            "network_info": {
                "local_ip": get_local_ip(),
                "hostname": socket.gethostname()
            }
        }
        
        return {
            "success": True,
            "data": system_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取系统信息失败: {str(e)}")
