# AI-NAS Control Center

AI-NAS 控制中心是一个统一的系统管理平台，提供系统升级、监控、配置管理等功能。

## 🚀 功能特性

### 核心功能
- **统一控制面板**: 现代化的Web界面，统一管理系统各个模块
- **模块化架构**: 支持插件式功能模块，易于扩展
- **实时状态监控**: 实时显示系统状态和模块运行情况
- **API接口**: 提供RESTful API，支持第三方集成

### 当前模块
- **升级模块**: 系统版本管理和自动升级 ✅
- **监控模块**: 系统资源监控（CPU、内存、磁盘、网络） ✅
- **配置模块**: 系统配置管理（开发中）
- **日志模块**: 日志查看和分析（开发中）

#### 监控模块功能
- **实时监控**: CPU使用率、内存使用率、磁盘使用率
- **数据收集**: 系统信息、进程状态、IO统计
- **历史数据**: 自动存储历史监控数据，支持趋势分析
- **Web界面**: 现代化监控仪表板，实时图表显示，显示本机IP地址
- **API接口**: 完整的RESTful API，支持第三方集成
- **智能控制**: 程序启动时自动开始监控，一键切换监控状态

## 📦 安装

### 从源码安装
```bash
git clone https://github.com/ai-nas/ai-nas-control.git
cd ai-nas-control
pip install -e .
```

### 依赖要求
- Python 3.8+
- FastAPI
- Uvicorn
- PyYAML
- Requests
- psutil

## 🚀 快速开始

### 1. 启动控制中心
```bash
python main.py --control
```
访问 http://localhost:8003 查看统一控制面板

### 2. 启动监控服务
```bash
python main.py --monitor
```
访问 http://localhost:8004 查看监控仪表板

### 3. 测试监控功能
```bash
python test_monitor.py
```

## 🎯 使用方法

### 启动控制中心
```bash
# 启动控制中心（默认端口8003）
python main.py --control

# 或使用CLI
ai-nas-control --control
```

### 启动升级服务器（兼容模式）
```bash
# 启动升级服务器（端口8002）
python main.py --upgrade

# 或使用CLI
ai-nas-upgrade
```

### 启动监控服务
```bash
# 启动监控服务（端口8004）
python main.py --monitor

# 或使用CLI
ai-nas-monitor
```

### 命令行检查更新
```bash
# 检查系统更新
python main.py --check

# 或使用CLI
ai-nas-upgrade-check
```

## 🌐 访问地址

- **控制中心**: http://localhost:8003
- **升级模块**: http://localhost:8002
- **监控模块**: http://localhost:8004
- **API文档**: http://localhost:8003/docs

## 📁 项目结构

```
ai-nas-control/
├── main.py                          # 主启动器
├── ai_nas_control/
│   ├── __init__.py
│   ├── cli.py                       # CLI入口
│   ├── core/                        # 核心模块
│   │   ├── control_manager.py       # 控制管理器
│   │   └── __init__.py
│   ├── api/                         # API模块
│   │   ├── server.py                # API服务器
│   │   └── __init__.py
│   ├── modules/                     # 功能模块
│   │   ├── upgrade/                 # 升级模块
│   │   │   ├── core/                # 升级核心逻辑
│   │   │   │   ├── installer.py     # 安装器（权限设置、配置合并）
│   │   │   │   ├── downloader.py    # 下载器
│   │   │   │   ├── version_checker.py # 版本检查器
│   │   │   │   └── upgrade_manager.py # 升级管理器
│   │   │   ├── ui/                  # 升级界面
│   │   │   ├── config/              # 升级配置
│   │   │   │   └── settings.py      # 配置管理
│   │   │   └── __init__.py
│   │   ├── monitor/                 # 监控模块
│   │   │   ├── core/                # 监控核心逻辑
│   │   │   ├── collectors/          # 数据收集器
│   │   │   ├── ui/                  # 监控界面
│   │   │   ├── api/                 # 监控API
│   │   │   └── __init__.py
│   │   └── __init__.py
│   └── ui/                          # 主界面（预留）
├── scripts/                         # 脚本文件
├── config/                          # 配置文件
└── pyproject.toml                   # 项目配置
```

## 🔧 配置

### 控制中心配置
控制中心使用默认配置，端口8003，可通过环境变量自定义：

```bash
export CONTROL_HOST=0.0.0.0
export CONTROL_PORT=8003
```

### 升级模块配置
升级模块配置文件位于 `config/upgrade.conf`：

```ini
[DEFAULT]
FTP_HOST = 192.168.3.222
FTP_PORT = 2121
FTP_PATH = ./white_test
AI_NAS_ROOT = /home/perfxlab/litongping/AI-NAS/ai_nas
DOWNLOAD_DIR = /home/perfxlab/litongping/AI-NAS/downloads
BACKUP_DIR = /home/perfxlab/litongping/AI-NAS/backups
TEMP_DIR = /home/perfxlab/litongping/AI-NAS/temp
```

**重要特性：**
- **自动权限设置**: 升级过程中自动为关键脚本设置执行权限
- **用户服务支持**: 完全支持systemd用户服务
- **智能配置合并**: 保留用户配置的同时添加新版本功能
- **FTP路径修复**: 正确处理相对路径和绝对路径

### 监控模块配置
监控模块使用默认配置，端口8004，可通过环境变量自定义：

```bash
export MONITOR_HOST=0.0.0.0
export MONITOR_PORT=8004
```

监控配置包括：
- **采集间隔**: CPU(5s)、内存(10s)、磁盘(30s)、进程(60s)
- **数据保留**: 实时数据24小时，历史数据30天
- **监控阈值**: CPU(80%)、内存(85%)、磁盘(90%)
- **智能特性**: 自动启动监控、一键切换状态、显示本机IP

## 🚀 开发

### 代码清理记录
**已清理的冗余代码：**
- ✅ 删除未使用的 `core/config.py`（冗余配置文件）
- ✅ 删除未使用的 `internal_version_server.py`（内部版本服务器）
- ✅ 删除未使用的 `remote_version_extractor.py`（远程版本提取器）
- ✅ 删除测试文件 `test_*.py`（应移至tests目录）

**修复的问题：**
- ✅ FTP路径处理bug（相对路径拼接问题）
- ✅ 权限设置功能（用户服务权限问题）
- ✅ 配置文件路径计算错误
- ✅ API路径更新（`/api/start-upgrade`）

### 添加新模块
1. 在 `ai_nas_control/modules/` 下创建新模块目录
2. 实现模块管理器和配置类
3. 在 `ControlManager` 中注册新模块
4. 更新API路由和界面

### 运行测试
```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 代码格式化
black ai_nas_control/

# 类型检查
mypy ai_nas_control/
```

## 📝 API文档

### 控制中心API

#### 获取系统状态
```http
GET /api/status
```

#### 获取模块列表
```http
GET /api/modules
```

#### 启用/禁用模块
```http
POST /api/modules/{module_name}/enable
POST /api/modules/{module_name}/disable
```

#### 执行模块命令
```http
POST /api/modules/{module_name}/command/{command}
```

### 升级模块API

#### 检查更新
```http
POST /api/check-updates
```

#### 开始升级
```http
POST /api/start-upgrade
Content-Type: application/json
{"version": "5.2.4"}
```

#### 获取升级状态
```http
GET /api/status
```

#### 获取备份列表
```http
GET /api/backups
```

### 监控模块API

#### 获取监控状态
```http
GET /api/monitor/status
```

#### 获取当前监控数据
```http
GET /api/monitor/data/current
```

#### 获取历史监控数据
```http
GET /api/monitor/data/history?collector=cpu&hours=24
```

#### 获取系统信息
```http
GET /api/monitor/system-info
```

#### 启动/停止监控
```http
POST /api/monitor/start
POST /api/monitor/stop
```

#### 控制收集器
```http
POST /api/monitor/collectors/{name}/enable
POST /api/monitor/collectors/{name}/disable
```

## 🤝 贡献

欢迎贡献代码！请遵循以下步骤：

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🔗 相关链接

- [AI-NAS 主系统](https://github.com/ai-nas/ai-nas)
- [文档](https://ai-nas-control.readthedocs.io)
- [问题反馈](https://github.com/ai-nas/ai-nas-control/issues)

## 📞 支持

如有问题或建议，请通过以下方式联系：

- 提交 [Issue](https://github.com/ai-nas/ai-nas-control/issues)
- 发送邮件至 team@ai-nas.com
- 加入我们的讨论群