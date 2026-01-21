#!/bin/bash
# AI-NAS Upgrade System Installation Script

set -e

echo "🚀 Installing AI-NAS Upgrade System..."

# 检查Python版本
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.8"

if [ "$(printf '%s
' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python $required_version or higher is required. Found: $python_version"
    exit 1
fi

# 创建虚拟环境
echo "📦 Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 安装依赖
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# 安装包
echo "🔧 Installing package..."
pip install -e .

# 创建配置目录
echo "⚙️  Setting up configuration..."
mkdir -p ~/.config/ai-nas-upgrade
cp config/upgrade.conf ~/.config/ai-nas-upgrade/

echo "✅ Installation completed!"
echo ""
echo "Usage:"
echo "  ai-nas-upgrade --help"
echo "  ai-nas-upgrade-server"
echo "  ai-nas-upgrade-check"
