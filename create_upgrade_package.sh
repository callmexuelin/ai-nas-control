#!/bin/bash
"""
AI-NAS 升级包打包脚本
排除不应该包含在升级包中的目录
"""

# 设置变量
AI_NAS_ROOT="/home/ai-nas/perfxlab/v5/ai_nas"
VERSION="5.0.2"
OUTPUT_DIR="/home/ai-nas/下载"
PACKAGE_NAME="ai_nas_v${VERSION}.zip"

# 要排除的目录（这些目录不应该包含在升级包中）
EXCLUDE_DIRS=(
    "data"           # 用户数据目录
    "venv"           # 虚拟环境
    "logs"           # 日志文件
    "uploads"        # 上传文件
    "processed"     # 处理后的文件
    "markdown"       # Markdown文件
    "__pycache__"   # Python缓存
    "*.pyc"         # Python编译文件
    ".git"          # Git目录
    "*.log"         # 日志文件
    "*.tmp"         # 临时文件
)

echo "🚀 开始打包 AI-NAS 升级包 v${VERSION}"
echo "================================================"

# 进入AI-NAS根目录
cd "$AI_NAS_ROOT"

# 创建排除参数
EXCLUDE_ARGS=""
for dir in "${EXCLUDE_DIRS[@]}"; do
    EXCLUDE_ARGS="$EXCLUDE_ARGS -x $dir"
done

# 打包升级包
echo "📦 正在打包升级包..."
echo "排除目录: ${EXCLUDE_DIRS[*]}"

# 使用zip命令打包，排除所有本地数据和用户配置
zip -r "$OUTPUT_DIR/$PACKAGE_NAME" . \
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
    -x "*.db" \
    -x "desktop_app.log" \
    -x "alembic.ini" \
    -x "alembic/versions/*" \
    -x "ai_nas/data/*" \
    -x "ai_nas/venv/*"

if [ $? -eq 0 ]; then
    echo "✅ 升级包打包成功: $OUTPUT_DIR/$PACKAGE_NAME"
    
    # 显示包大小
    PACKAGE_SIZE=$(du -h "$OUTPUT_DIR/$PACKAGE_NAME" | cut -f1)
    echo "📊 包大小: $PACKAGE_SIZE"
    
    # 显示包内容概览
    echo "📋 包内容概览:"
    unzip -l "$OUTPUT_DIR/$PACKAGE_NAME" | head -20
    echo "..."
    
else
    echo "❌ 打包失败"
    exit 1
fi

echo "================================================"
echo "🎉 升级包创建完成！"
echo "📍 位置: $OUTPUT_DIR/$PACKAGE_NAME"
echo "🔧 建议: 将此包上传到FTP服务器进行测试"
