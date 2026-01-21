"""
监控模块API服务器
"""

import asyncio
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from .routes import router, set_monitor_manager
from ..core.monitor_manager import MonitorManager

class MonitorAPIServer:
    """监控API服务器"""
    
    def __init__(self, host: str = None, port: int = None):
        # 从环境变量或配置读取，有默认值
        import os
        if host is None:
            host = os.getenv('MONITOR_HOST', '0.0.0.0')
        if port is None:
            port = int(os.getenv('MONITOR_PORT', '8004'))
        self.host = host
        self.port = port
        self.app = FastAPI(
            title="AI-NAS Monitor API",
            description="AI-NAS 资源监控API服务",
            version="1.0.0"
        )
        self.monitor_manager = MonitorManager()
        
        # 设置路由
        self._setup_routes()
    
    def _setup_routes(self):
        """设置路由"""
        # 添加API路由
        self.app.include_router(router)
        
        # 静态文件服务
        ui_dir = Path(__file__).parent.parent / "ui"
        if ui_dir.exists():
            self.app.mount("/static", StaticFiles(directory=ui_dir / "static"), name="static")
        
        # 根路径返回监控仪表板
        @self.app.get("/")
        async def root():
            dashboard_path = Path(__file__).parent.parent / "ui" / "dashboard.html"
            if dashboard_path.exists():
                return FileResponse(dashboard_path)
            return {"message": "AI-NAS Monitor API", "docs": "/docs"}
    
    async def start(self):
        """启动服务器"""
        # 设置API路由中的监控管理器实例
        set_monitor_manager(self.monitor_manager)
        
        # 启动监控管理器
        self.monitor_manager.start()
        
        # 配置uvicorn
        config = uvicorn.Config(
            app=self.app,
            host=self.host,
            port=self.port,
            log_level="info"
        )
        
        # 启动服务器
        server = uvicorn.Server(config)
        await server.serve()
    
    def stop(self):
        """停止服务器"""
        self.monitor_manager.stop()
