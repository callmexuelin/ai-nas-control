#!/bin/bash
# AI-NAS Upgrade System Uninstallation Script

set -e

echo "🗑️  Uninstalling AI-NAS Upgrade System..."

# 停止服务
if systemctl is-active --quiet ai-nas-upgrade; then
    echo "🛑 Stopping service..."
    sudo systemctl stop ai-nas-upgrade
    sudo systemctl disable ai-nas-upgrade
fi

# 卸载包
if [ -d "venv" ]; then
    echo "📦 Uninstalling package..."
    source venv/bin/activate
    pip uninstall -y ai-nas-upgrade
fi

# 清理配置文件
echo "🧹 Cleaning up configuration..."
rm -rf ~/.config/ai-nas-upgrade

echo "✅ Uninstallation completed!"
