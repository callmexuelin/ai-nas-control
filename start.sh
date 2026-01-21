#!/bin/bash
# AI-NAS 升级系统启动脚本

echo "🚀 AI-NAS 升级系统启动器"
echo "================================"

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装"
    exit 1
fi

# 进入项目目录
cd "$(dirname "$0")"

# 检查参数
case "${1:-server}" in
    "server")
        echo "📡 启动升级服务器..."
        python3 main.py --server --download-dir "/home/ai-nas/下载"
        ;;
    "browser")
        echo "🌐 启动升级服务器并打开浏览器..."
        python3 main.py --browser --download-dir "/home/ai-nas/下载"
        ;;
    "check")
        echo "🔍 检查更新..."
        python3 main.py --check --download-dir "/home/ai-nas/下载"
        ;;
    "version")
        echo "📋 版本信息..."
        python3 main.py --version
        ;;
    *)
        echo "用法: $0 [server|browser|check|version]"
        echo ""
        echo "选项:"
        echo "  server   - 启动升级服务器 (默认)"
        echo "  browser  - 启动服务器并打开浏览器"
        echo "  check    - 检查更新"
        echo "  version  - 显示版本信息"
        echo ""
        echo "访问地址: http://192.168.3.96:8002/"
        exit 1
        ;;
esac
