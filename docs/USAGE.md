# AI-NAS 升级系统使用说明

## 📋 **概述**

AI-NAS 升级系统支持通过FTP服务器检查和下载远程版本文件，提供完整的升级管理功能。

## 🚀 **启动方式**

### **1. 使用默认配置启动**
```bash
cd /home/ai-nas/perfxlab/v5/upgrade
python startup_configurable.py --server
```

### **2. 指定下载目录启动**
```bash
python startup_configurable.py --server --download-dir "/path/to/your/downloads"
```

### **3. 启动并打开浏览器**
```bash
python startup_configurable.py --browser --download-dir "/home/ai-nas/下载"
```

### **4. 命令行检查更新**
```bash
python startup_configurable.py --check --download-dir "/home/ai-nas/下载"
```

## ⚙️ **配置文件**

### **配置文件位置**
```
/home/ai-nas/perfxlab/v5/upgrade/upgrade_config.ini
```

### **配置项说明**
```ini
[DEFAULT]
# 下载目录配置
DOWNLOAD_DIR = /home/ai-nas/下载

# FTP服务器配置
FTP_HOST = 192.168.3.222
FTP_PORT = 2121

# 升级服务配置
UPGRADE_SERVER_HOST = 0.0.0.0
UPGRADE_SERVER_PORT = 8002

# AI-NAS应用配置
AI_NAS_ROOT = /home/ai-nas/perfxlab/v5/ai_nas
BACKUP_DIR = /home/ai-nas/perfxlab/v5/upgrade/backups
```

## 🌐 **访问地址**

### **独立升级服务**
- **升级界面**: `http://192.168.3.96:8002/`
- **API状态**: `http://192.168.3.96:8002/api/status`
- **检查更新**: `http://192.168.3.96:8002/api/check-updates`

### **AI-NAS集成模块**
- **升级界面**: `http://192.168.3.96:8000/api/v1/upgrade/`
- **API状态**: `http://192.168.3.96:8000/api/v1/upgrade/status`
- **检查更新**: `http://192.168.3.96:8000/api/v1/upgrade/check`

## 📁 **文件结构**

```
/home/ai-nas/perfxlab/v5/
├── ai_nas/                           # AI-NAS主应用
│   ├── app/modules/upgrade/          # 集成升级模块
│   └── ...
└── upgrade/                          # 独立升级服务
    ├── upgrade_config.ini            # 配置文件
    ├── startup_configurable.py       # 配置化启动器
    ├── backups/                      # 版本备份目录
    └── ...

# 用户下载目录（可配置）
/home/ai-nas/下载/
├── ai_nas_v5.0.1.zip                # 版本5.0.1
└── ai_nas_v5.0.2.zip                # 版本5.0.2（最新）

# 远程FTP服务器
ftp://192.168.3.222:2121/
├── ai_nas_v5.0.1.zip
└── ai_nas_v5.0.2.zip
```

## 🔧 **功能特性**

### **1. 智能版本检测**
- 自动扫描FTP服务器上的版本文件
- 按版本号智能排序，选择最新版本
- 支持多种文件名格式：`ai_nas_v5.0.1.zip`、`ai-nas-5.0.1.tar.gz`

### **2. 配置化下载**
- 下载目录可通过配置文件或命令行参数指定
- 默认下载到 `/home/ai-nas/下载`
- 支持文件存在检查，避免重复下载

### **3. 版本信息提取**
- 从压缩包中自动提取版本信息
- 支持从 `ai_nas/config.yaml` 读取版本号
- 验证版本信息准确性

### **4. 双界面支持**
- 独立升级服务界面（端口8002）
- AI-NAS集成升级界面（端口8000）
- 两个界面使用相同的数据源

## 📊 **API 端点**

### **独立升级服务API**
- `GET /` - 升级界面HTML
- `GET /api/status` - 获取升级状态
- `POST /api/check-updates` - 检查更新
- `POST /api/start-upgrade` - 开始升级
- `GET /api/backups` - 获取备份列表
- `POST /api/rollback` - 回滚到指定版本

### **AI-NAS集成API**
- `GET /api/v1/upgrade/` - 集成升级界面
- `GET /api/v1/upgrade/status` - 获取状态
- `POST /api/v1/upgrade/check` - 检查更新
- `POST /api/v1/upgrade/start` - 开始升级

## 🔄 **升级流程**

1. **版本检查** - 连接FTP服务器，扫描版本文件
2. **智能选择** - 按版本号排序，选择最新版本
3. **下载文件** - 下载到配置的下载目录
4. **版本提取** - 从压缩包中提取版本信息
5. **版本比较** - 与当前版本比较，确定是否需要更新
6. **升级执行** - 备份、停止、安装、启动新版本

## 🛠️ **自定义配置**

### **修改下载目录**
编辑 `upgrade_config.ini` 文件：
```ini
DOWNLOAD_DIR = /your/custom/download/path
```

### **修改FTP服务器**
```ini
FTP_HOST = your.ftp.server.com
FTP_PORT = 21
```

### **修改服务端口**
```ini
UPGRADE_SERVER_PORT = 8003
```

## 🚨 **注意事项**

1. **权限要求** - 确保对下载目录有读写权限
2. **网络连接** - 需要能够访问FTP服务器
3. **磁盘空间** - 确保有足够空间存储下载文件
4. **文件格式** - 支持 `.zip` 和 `.tar.gz` 格式
5. **版本命名** - 文件名应包含版本号信息

## 📝 **日志信息**

系统会输出详细的日志信息：
- 配置文件加载状态
- 版本文件扫描结果
- 下载进度和状态
- 版本信息提取结果

## 🔍 **故障排除**

### **常见问题**
1. **配置文件加载失败** - 检查文件格式和权限
2. **FTP连接失败** - 检查网络连接和服务器状态
3. **下载失败** - 检查磁盘空间和权限
4. **版本提取失败** - 检查压缩包格式和内容

### **调试方法**
```bash
# 启用详细日志
python startup_configurable.py --check --download-dir "/home/ai-nas/下载"

# 检查配置文件
cat /home/ai-nas/perfxlab/v5/upgrade/upgrade_config.ini

# 检查下载目录
ls -la /home/ai-nas/下载/
```
