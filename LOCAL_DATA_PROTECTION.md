# AI-NAS 本地数据保护清单

## 🔒 **不应该被远程包覆盖的本地数据**

### 1. **用户数据目录**
- `data/` - 用户上传和处理的数据
- `data/processed/` - 处理后的文件
- `uploads/` - 用户上传的文件（如果存在）
- `markdown/` - 生成的Markdown文件（如果存在）

### 2. **环境配置**
- `venv/` - Python虚拟环境
- `.env` - 环境变量文件（如果存在）
- `*.log` - 日志文件（如 `desktop_app.log`）

### 3. **用户自定义配置**
- `config.yaml` - **部分配置需要保护**
  - `ai.llm.api_key` - API密钥
  - `ai.vlm.api_key` - API密钥  
  - `app.secret_key` - 应用密钥
  - `database.*` - 数据库配置
  - `redis.*` - Redis配置
  - `paths.*` - 用户自定义路径

### 4. **运行时文件**
- `__pycache__/` - Python缓存目录
- `*.pyc` - Python编译文件
- `*.backup` - 备份文件
- `*.tmp` - 临时文件

### 5. **用户自定义脚本**
- 用户可能修改的脚本文件
- 自定义的配置文件

## ✅ **可以被远程包覆盖的文件**

### 1. **应用程序代码**
- `app/` - 应用程序代码
- `static/` - 静态资源
- `scripts/` - 系统脚本
- `tools/` - 工具脚本

### 2. **系统配置文件**
- `requirements.txt` - 依赖列表
- `docker-compose.yml` - Docker配置
- `nginx.conf` - Nginx配置
- `alembic.ini` - 数据库迁移配置

### 3. **文档和说明**
- `README.md` - 项目说明
- `docs/` - 文档目录
- `.gitignore` - Git忽略文件

## 🛡️ **升级保护策略**

### 1. **完全排除的目录**
```bash
# 这些目录完全不应该包含在升级包中
data/
venv/
logs/
uploads/
processed/
markdown/
__pycache__/
*.pyc
*.log
*.backup
*.tmp
```

### 2. **智能合并的文件**
```bash
# 这些文件需要智能合并，保留用户配置
config.yaml  # 合并策略：保留用户API密钥、数据库配置等
.env         # 完全保留
```

### 3. **升级包应该包含**
```bash
# 应用程序代码
app/
static/
scripts/
tools/
docs/

# 系统配置文件（可覆盖）
requirements.txt
docker-compose.yml
nginx.conf
alembic.ini
README.md
.gitignore
```

## 🔧 **建议的升级包制作脚本**

```bash
#!/bin/bash
# 创建安全的升级包，排除所有本地数据

zip -r "ai_nas_v${VERSION}.zip" . \
    -x "data/*" \
    -x "venv/*" \
    -x "logs/*" \
    -x "uploads/*" \
    -x "processed/*" \
    -x "markdown/*" \
    -x "__pycache__/*" \
    -x "*.pyc" \
    -x "*.log" \
    -x "*.backup" \
    -x "*.tmp" \
    -x ".env*" \
    -x ".git/*" \
    -x "*.sqlite*" \
    -x "*.db"
```

## ⚠️ **重要提醒**

1. **API密钥保护**: `config.yaml` 中的API密钥绝对不能覆盖
2. **数据库配置**: 数据库连接信息必须保留
3. **用户数据**: 所有用户上传和处理的数据必须保护
4. **环境配置**: 虚拟环境和环境变量必须保持现有状态
5. **日志文件**: 日志文件包含运行历史，不应被覆盖

这样的保护策略确保了升级过程中用户数据的安全，同时允许应用程序代码的正常更新。
