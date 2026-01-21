# AI-NAS 资源监控模块

AI-NAS 资源监控模块提供全面的系统硬件资源监控功能，实时监控CPU、内存、磁盘、网络等关键指标。

## 🚀 功能特性

### 核心功能
- **实时监控**: 实时收集和显示系统资源使用情况
- **数据存储**: 自动存储历史监控数据，支持数据查询和分析
- **Web界面**: 现代化的监控仪表板，支持实时图表和趋势分析
- **API接口**: 完整的RESTful API，支持第三方集成
- **模块化设计**: 支持独立运行和集成到控制中心

### 监控指标

#### 1. 系统资源
- **CPU**: 使用率、负载、频率、时间统计
- **内存**: 使用率、可用内存、交换分区状态
- **磁盘**: 综合使用率（按容量加权）、根目录使用率、IOPS、读写速度、分区信息

#### 2. 进程监控
- **进程状态**: 运行状态、资源占用
- **目标进程**: 重点监控AI-NAS相关进程
- **性能排行**: CPU和内存使用率排行

#### 3. 系统信息
- **平台信息**: 操作系统、版本、架构
- **运行时间**: 系统启动时间和运行时长
- **用户信息**: 当前登录用户数量

## 📁 模块结构

```
monitor/
├── __init__.py                 # 模块初始化
├── core/                       # 核心组件
│   ├── __init__.py
│   ├── config.py              # 配置管理
│   └── monitor_manager.py     # 监控管理器
├── collectors/               # 数据收集器
│   ├── __init__.py
│   ├── base_collector.py     # 基础收集器接口
│   ├── system_collector.py   # 系统信息收集器
│   ├── cpu_collector.py      # CPU监控收集器
│   ├── memory_collector.py   # 内存监控收集器
│   ├── disk_collector.py     # 磁盘监控收集器
│   ├── network_collector.py  # 网络监控收集器
│   └── process_collector.py  # 进程监控收集器
├── ui/                        # 用户界面
│   ├── dashboard.html        # 监控仪表板
│   └── static/              # 静态资源
│       ├── css/
│       └── js/
└── api/                      # API接口
    ├── __init__.py
    └── routes.py            # API路由
```

## 🔧 配置说明

### 基础配置
```python
# 监控服务配置
monitor_service_port = 8004
monitor_service_host = "127.0.0.1"

# 数据收集间隔（秒）
collection_intervals = {
    'cpu': 5,        # CPU数据采集间隔
    'memory': 10,    # 内存数据采集间隔
    'disk': 30,      # 磁盘数据采集间隔
    'process': 60,   # 进程数据采集间隔
}

# 数据保留策略
data_retention_hours = 24    # 实时数据保留时间
data_retention_days = 30     # 历史数据保留时间
max_data_points = 1000       # 最大数据点数量
```

### 监控阈值
```python
thresholds = {
    'cpu_usage': 80,      # CPU使用率告警阈值
    'memory_usage': 85,   # 内存使用率告警阈值
    'disk_usage': 90,     # 磁盘使用率告警阈值
    'disk_temp': 60,      # 磁盘温度告警阈值
    'load_avg': 4.0,      # 系统负载告警阈值
}
```

## 🌐 API接口

### 基础接口
- `GET /api/monitor/status` - 获取监控系统状态
- `GET /api/monitor/collectors` - 获取所有收集器状态
- `GET /api/monitor/config` - 获取监控配置
- `GET /api/monitor/system-info` - 获取系统信息（包括IP地址）

### 数据接口
- `GET /api/monitor/data/current` - 获取当前监控数据
- `GET /api/monitor/data/history` - 获取历史监控数据
- `GET /api/monitor/metrics` - 获取可用指标列表

### 控制接口
- `POST /api/monitor/start` - 启动监控服务
- `POST /api/monitor/stop` - 停止监控服务
- `POST /api/monitor/collectors/{name}/enable` - 启用指定收集器
- `POST /api/monitor/collectors/{name}/disable` - 禁用指定收集器

## 🎯 使用方法

### 1. 启动监控服务
```python
from ai_nas_control.modules.monitor import MonitorManager

# 创建监控管理器
monitor_manager = MonitorManager()

# 启动监控
monitor_manager.start()
```

### 2. 获取监控数据
```python
# 获取当前数据
current_data = monitor_manager.get_current_data()

# 获取历史数据
historical_data = monitor_manager.get_historical_data('cpu', hours=24)

# 获取系统摘要
summary = monitor_manager.get_system_summary()
```

### 3. 控制收集器
```python
# 启用/禁用收集器
monitor_manager.enable_collector('cpu')
monitor_manager.disable_collector('network')

# 获取收集器状态
status = monitor_manager.get_collector_status()
```

## 💾 磁盘监控特性

### 综合磁盘使用率计算
监控系统采用**按容量加权**的算法计算综合磁盘使用率，提供更准确的存储状况评估：

#### 计算方式
```
综合使用率 = (所有重要分区已使用空间总和 / 所有重要分区总容量) × 100%
```

#### 分区过滤策略
系统会自动过滤以下特殊用途分区，只监控重要的存储分区：

**排除的分区类型：**
- 虚拟文件系统：`tmpfs`, `devtmpfs`, `proc`, `sysfs`, `cgroup`
- Loop设备：`/dev/loop*`（Snap包）
- 特殊挂载点：`/dev`, `/proc`, `/sys`, `/tmp`, `/run`, `/dev/shm`
- Snap挂载点：`/snap/*`
- 用户运行时目录：`/run/user/*`

**监控的分区类型：**
- 根目录：`/`
- 数据存储分区：`/data`, `/home`, `/var`等
- 其他重要挂载点：如`/public1`, `/public2`等

#### 优势
1. **准确性**：避免被小容量但高使用率的分区误导
2. **实用性**：重点关注实际存储空间的使用情况
3. **多盘支持**：完美支持NAS等多盘存储环境
4. **智能过滤**：自动排除系统临时文件和虚拟文件系统

## 📊 数据格式

### 当前数据格式
```json
{
  "cpu": {
    "timestamp": "2024-01-01T12:00:00",
    "cpu_percent": 25.5,
    "cpu_per_core": [20.1, 30.2, 25.8, 25.9],
    "cpu_freq": {
      "current": 2400.0,
      "min": 800.0,
      "max": 3200.0
    },
    "load_avg": {
      "1min": 1.2,
      "5min": 1.5,
      "15min": 1.8
    }
  },
  "memory": {
    "timestamp": "2024-01-01T12:00:00",
    "virtual_memory": {
      "total_gb": 16.0,
      "available_gb": 8.5,
      "used_gb": 7.5,
      "percent": 46.9
    }
  },
  "disk": {
    "timestamp": "2024-01-01T12:00:00",
    "root_disk": {
      "total_gb": 915.32,
      "used_gb": 532.16,
      "free_gb": 336.6,
      "percent": 58.14
    },
    "overall_disk": {
      "total_gb": 16.4,
      "used_gb": 7.4,
      "free_gb": 9.0,
      "percent": 45.12,
      "important_partitions_count": 3
    },
    "partitions": [
      {
        "device": "/dev/sda2",
        "mountpoint": "/",
        "fstype": "ext4",
        "total_gb": 915.32,
        "used_gb": 532.16,
        "free_gb": 336.6,
        "percent": 58.14
      }
    ],
    "important_partitions": [
      {
        "device": "/dev/sda2",
        "mountpoint": "/",
        "fstype": "ext4",
        "total_gb": 915.32,
        "used_gb": 532.16,
        "free_gb": 336.6,
        "percent": 58.14
      }
    ]
  }
}
```

## 🔮 高级特性（规划中）

### 1. 智能告警系统
- **阈值告警**: 可配置的资源使用阈值告警
- **趋势告警**: 基于趋势的预测性告警
- **异常检测**: 基于历史数据的异常检测
- **告警通知**: 邮件、Webhook、系统通知

### 2. 可视化增强
- **3D图表**: 使用Three.js实现3D资源可视化
- **热力图**: 显示资源使用热力图
- **拓扑图**: 显示系统组件关系图
- **自定义仪表板**: 用户可自定义监控面板

### 3. 性能分析
- **资源预测**: 基于历史数据预测资源使用趋势
- **容量规划**: 提供容量规划建议
- **性能优化**: 自动识别性能瓶颈
- **报告生成**: 自动生成性能分析报告

### 4. 扩展功能
- **GPU监控**: 支持NVIDIA GPU监控
- **容器监控**: 支持Docker容器资源监控
- **自定义指标**: 支持用户自定义监控指标
- **数据导出**: 支持多种格式的数据导出

## 🛠️ 开发指南

### 添加新的数据收集器
1. 继承 `BaseCollector` 类
2. 实现 `collect()` 和 `get_metrics()` 方法
3. 在 `MonitorManager` 中注册新收集器

```python
class CustomCollector(BaseCollector):
    def __init__(self):
        super().__init__("custom", "自定义收集器")
    
    def collect(self) -> Dict[str, Any]:
        # 实现数据收集逻辑
        return {"timestamp": datetime.now().isoformat(), "value": 100}
    
    def get_metrics(self) -> List[str]:
        return ["value"]
```

### 自定义监控指标
1. 在收集器中添加新的指标
2. 更新 `get_metrics()` 方法
3. 在Web界面中添加相应的显示

## 📝 更新日志

### v1.1.0 (2024-12-19)
- **磁盘监控优化**: 实现按容量加权的综合磁盘使用率计算
- **智能分区过滤**: 自动过滤虚拟文件系统和特殊用途分区
- **多盘支持**: 完美支持NAS等多盘存储环境
- **界面更新**: 监控面板显示"综合磁盘使用率"
- **向后兼容**: 保持原有API接口兼容性

### v1.0.0 (2024-01-01)
- 初始版本发布
- 实现基础监控功能
- 支持CPU、内存、磁盘、网络监控
- 提供Web监控界面
- 完整的API接口

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🔗 相关链接

- [AI-NAS 主系统](../README.md)
- [控制中心文档](../../README.md)
- [API文档](../../docs/api.md)
