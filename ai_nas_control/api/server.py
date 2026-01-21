#!/usr/bin/env python3
"""
AI-NAS 控制中心 API 服务器
提供统一的API接口
"""

import asyncio
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path

from ..core.control_manager import ControlManager
from ..modules.backup.core.backup_manager import BackupManager

class ControlAPIServer:
    """控制中心API服务器"""
    
    def __init__(self, host: str = None, port: int = None):
        # 从环境变量读取，有默认值
        import os
        if host is None:
            host = os.getenv('CONTROL_HOST', '0.0.0.0')
        if port is None:
            port = int(os.getenv('CONTROL_PORT', '8003'))
        self.host = host
        self.port = port
        self.logger = logging.getLogger("control_api")
        self.control_manager = ControlManager()
        self.backup_manager = BackupManager()
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """创建FastAPI应用"""
        app = FastAPI(
            title="AI-NAS Control Center",
            description="AI-NAS 系统控制中心",
            version="1.0.0"
        )
        
        # 静态文件服务
        static_dir = Path(__file__).parent.parent.parent / "static"
        static_dir.mkdir(exist_ok=True)
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
        
        # API路由
        @app.get("/", response_class=HTMLResponse)
        async def get_control_ui():
            """获取控制中心界面"""
            return self._get_control_html()
        
        @app.get("/api/status")
        async def get_system_status():
            """获取系统状态"""
            try:
                status = await self.control_manager.get_system_status()
                return status
            except Exception as e:
                self.logger.error(f"获取系统状态失败: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/modules")
        async def get_modules():
            """获取所有模块"""
            modules = self.control_manager.get_all_modules()
            return {
                'modules': {
                    name: {
                        'name': module.name,
                        'description': module.description,
                        'enabled': module.enabled
                    }
                    for name, module in modules.items()
                }
            }
        
        @app.post("/api/modules/{module_name}/enable")
        async def enable_module(module_name: str):
            """启用模块"""
            success = self.control_manager.enable_module(module_name)
            if success:
                return {'success': True, 'message': f'模块 {module_name} 已启用'}
            else:
                raise HTTPException(status_code=404, detail=f'模块 {module_name} 不存在')
        
        @app.post("/api/modules/{module_name}/disable")
        async def disable_module(module_name: str):
            """禁用模块"""
            success = self.control_manager.disable_module(module_name)
            if success:
                return {'success': True, 'message': f'模块 {module_name} 已禁用'}
            else:
                raise HTTPException(status_code=404, detail=f'模块 {module_name} 不存在')
        
        @app.post("/api/modules/{module_name}/command/{command}")
        async def execute_module_command(module_name: str, command: str, data: Dict[str, Any] = None):
            """执行模块命令"""
            try:
                result = await self.control_manager.execute_module_command(
                    module_name, command, **(data or {})
                )
                return result
            except Exception as e:
                self.logger.error(f"执行模块命令失败: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # 升级模块专用API（保持兼容性）
        @app.post("/api/upgrade/check-updates")
        async def check_updates():
            """检查更新"""
            return await self.control_manager.execute_module_command('upgrade', 'check_updates')
        
        @app.post("/api/upgrade/start-upgrade")
        async def start_upgrade(data: Dict[str, Any] = None):
            """开始升级"""
            version = data.get('version') if data else None
            return await self.control_manager.execute_module_command('upgrade', 'start_upgrade', version=version)
        
        @app.get("/api/upgrade/status")
        async def get_upgrade_status():
            """获取升级状态"""
            return await self.control_manager.execute_module_command('upgrade', 'get_status')
        
        # 备份模块API
        @app.post("/api/backup/create")
        async def create_backup(data: Dict[str, Any] = None):
            """创建备份"""
            try:
                backup_name = data.get('backup_name') if data else None
                include_core_db = data.get('include_core_db', True) if data else True
                include_app_db = data.get('include_app_db', True) if data else True
                include_data = data.get('include_data', True) if data else True
                compress = data.get('compress', True) if data else True
                
                result = self.backup_manager.create_backup(
                    backup_name=backup_name,
                    include_core_db=include_core_db,
                    include_app_db=include_app_db,
                    include_data=include_data,
                    compress=compress
                )
                return result
            except Exception as e:
                self.logger.error(f"创建备份失败: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/backup/list")
        async def list_backups():
            """列出所有备份"""
            try:
                result = self.backup_manager.list_backups()
                return result
            except Exception as e:
                self.logger.error(f"列出备份失败: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/backup/info/{backup_name}")
        async def get_backup_info(backup_name: str):
            """获取备份信息"""
            try:
                result = self.backup_manager.get_backup_info(backup_name)
                return result
            except Exception as e:
                self.logger.error(f"获取备份信息失败: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        return app
    
    def _get_control_html(self) -> str:
        """获取控制中心界面HTML"""
        return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI-NAS 控制中心</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Helvetica', 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }
        
        .navbar {
            background: rgba(255, 255, 255, 0.1) !important;
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(255, 255, 255, 0.2);
            box-shadow: 0 2px 20px rgba(0,0,0,0.1);
        }
        
        .navbar-brand {
            color: white !important;
            font-weight: bold;
            font-size: 1.5rem;
        }
        
        .main-container {
            padding: 2rem 1rem;
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .page-header {
            text-align: center;
            margin-bottom: 3rem;
            color: white;
        }
        
        .page-title {
            font-size: 3rem;
            font-weight: 800;
            margin-bottom: 1rem;
            text-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        
        .control-card {
            background: white;
            border-radius: 20px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
        }
        
        .control-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 20px 40px rgba(0,0,0,0.15);
        }
        
        .module-card {
            background: #f8f9fa;
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            border-left: 4px solid #007bff;
        }
        
        .module-card.enabled {
            border-left-color: #28a745;
        }
        
        .module-card.disabled {
            border-left-color: #dc3545;
            opacity: 0.6;
        }
        
        .status-indicator {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.5rem 1rem;
            border-radius: 25px;
            font-weight: 600;
            font-size: 0.9rem;
        }
        
        .status-healthy {
            background: #c6f6d5;
            color: #2f855a;
        }
        
        .status-warning {
            background: #f6e05e;
            color: #b7791f;
        }
        
        .status-error {
            background: #fed7d7;
            color: #c53030;
        }
    </style>
</head>
<body>
    <!-- 导航栏 -->
    <nav class="navbar navbar-expand-lg">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">
                <i class="fas fa-cogs"></i> AI-NAS 控制中心
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" id="main-system-link" href="#" target="_blank" style="color: rgba(255,255,255,0.9);">
                    <i class="fas fa-external-link-alt"></i> 返回主系统
                </a>
            </div>
        </div>
    </nav>

    <!-- 主内容 -->
    <div class="main-container">
        <!-- 页面标题 -->
        <div class="page-header">
            <h1 class="page-title">
                <i class="fas fa-tachometer-alt"></i> 系统控制中心
            </h1>
            <p style="font-size: 1.2rem; opacity: 0.9; font-weight: 300;">
                统一管理AI-NAS系统的各个功能模块
            </p>
        </div>

        <div class="row">
            <!-- 系统状态 -->
            <div class="col-lg-6">
                <div class="control-card">
                    <h3><i class="fas fa-info-circle"></i> 系统状态</h3>
                    <div id="system-status">
                        <div class="status-indicator status-healthy" id="overall-status">
                            <i class="fas fa-check-circle"></i> 系统正常
                        </div>
                        <div class="mt-3">
                            <p><strong>系统版本:</strong> <span id="system-version">1.0.0</span></p>
                            <p><strong>运行时间:</strong> <span id="uptime">计算中...</span></p>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 模块管理 -->
            <div class="col-lg-6">
                <div class="control-card">
                    <h3><i class="fas fa-puzzle-piece"></i> 功能模块</h3>
                    <div id="modules-list">
                        <!-- 模块列表将通过JavaScript动态加载 -->
                    </div>
                </div>
            </div>
        </div>

        <!-- 快速操作 -->
        <div class="row">
            <div class="col-12">
                <div class="control-card">
                    <h3><i class="fas fa-bolt"></i> 快速操作</h3>
                    <div class="row">
                        <div class="col-md-3">
                            <button class="btn btn-primary w-100" onclick="checkSystemStatus()">
                                <i class="fas fa-sync-alt"></i> 刷新状态
                            </button>
                        </div>
                        <div class="col-md-3">
                            <button class="btn btn-success w-100" onclick="openUpgradeModule()">
                                <i class="fas fa-rocket"></i> 系统升级
                            </button>
                        </div>
                        <div class="col-md-3">
                            <button class="btn btn-info w-100" onclick="viewLogs()">
                                <i class="fas fa-file-alt"></i> 查看日志
                            </button>
                        </div>
                        <div class="col-md-3">
                            <button class="btn btn-warning w-100" onclick="systemSettings()">
                                <i class="fas fa-cog"></i> 系统设置
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // 页面加载时初始化
        document.addEventListener('DOMContentLoaded', function() {
            loadSystemStatus();
            loadModules();
        });
        
        // 加载系统状态
        async function loadSystemStatus() {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                
                document.getElementById('system-version').textContent = status.version;
                document.getElementById('uptime').textContent = '运行中';
                
                // 更新整体状态
                const overallStatus = document.getElementById('overall-status');
                if (status.overall_status === 'healthy') {
                    overallStatus.className = 'status-indicator status-healthy';
                    overallStatus.innerHTML = '<i class="fas fa-check-circle"></i> 系统正常';
                } else if (status.overall_status === 'warning') {
                    overallStatus.className = 'status-indicator status-warning';
                    overallStatus.innerHTML = '<i class="fas fa-exclamation-triangle"></i> 系统警告';
                } else {
                    overallStatus.className = 'status-indicator status-error';
                    overallStatus.innerHTML = '<i class="fas fa-times-circle"></i> 系统错误';
                }
            } catch (error) {
                console.error('加载系统状态失败:', error);
            }
        }
        
        // 加载模块列表
        async function loadModules() {
            try {
                const response = await fetch('/api/modules');
                const data = await response.json();
                const modulesList = document.getElementById('modules-list');
                
                modulesList.innerHTML = '';
                
                for (const [name, module] of Object.entries(data.modules)) {
                    const moduleCard = document.createElement('div');
                    moduleCard.className = `module-card ${module.enabled ? 'enabled' : 'disabled'}`;
                    
                    moduleCard.innerHTML = `
                        <div class="d-flex justify-content-between align-items-center">
                            <div>
                                <h5 class="mb-1">${module.name}</h5>
                                <p class="mb-0 text-muted">${module.description}</p>
                            </div>
                            <div>
                                <span class="badge ${module.enabled ? 'bg-success' : 'bg-danger'}">
                                    ${module.enabled ? '已启用' : '已禁用'}
                                </span>
                            </div>
                        </div>
                    `;
                    
                    modulesList.appendChild(moduleCard);
                }
            } catch (error) {
                console.error('加载模块列表失败:', error);
            }
        }
        
        // 快速操作函数
        function checkSystemStatus() {
            loadSystemStatus();
            loadModules();
        }
        
        function openUpgradeModule() {
            // 动态获取升级服务URL（使用当前主机名和配置的端口）
            const upgradePort = '8002'; // 可以从配置API获取，暂时使用默认值
            const hostname = window.location.hostname;
            window.open(`http://${hostname}:${upgradePort}`, '_blank');
        }
        
        function viewLogs() {
            alert('日志查看功能开发中...');
        }
        
        function systemSettings() {
            alert('系统设置功能开发中...');
        }
        
        // 定期更新状态
        setInterval(() => {
            loadSystemStatus();
        }, 30000); // 30秒更新一次
        
        // 动态设置主系统链接（使用当前主机名和配置的端口）
        (function() {
            const aiNasPort = '8000'; // 可以从配置API获取，暂时使用默认值
            const hostname = window.location.hostname;
            const mainSystemLink = document.getElementById('main-system-link');
            if (mainSystemLink) {
                mainSystemLink.href = `http://${hostname}:${aiNasPort}`;
            }
        })();
    </script>
</body>
</html>
        """
    
    async def start(self):
        """启动API服务器"""
        import uvicorn
        
        self.logger.info(f"启动AI-NAS控制中心API服务器: http://{self.host}:{self.port}")
        
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="info",
            access_log=True
        )
        
        server = uvicorn.Server(config)
        await server.serve()
