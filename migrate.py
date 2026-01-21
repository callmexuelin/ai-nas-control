#!/usr/bin/env python3
"""
AI-NAS Upgrade System Migration Script

将现有的upgrade模块迁移到完整的项目结构中
"""

import os
import shutil
import sys
from pathlib import Path

def migrate_project():
    """迁移项目结构"""
    
    # 源目录和目标目录
    source_dir = Path("/home/ai-nas/perfxlab/v5/upgrade")
    target_dir = Path("/home/ai-nas/perfxlab/v5/ai-nas-upgrade")
    
    print("🚀 开始迁移AI-NAS升级系统...")
    print(f"源目录: {source_dir}")
    print(f"目标目录: {target_dir}")
    
    # 确保目标目录存在
    target_dir.mkdir(exist_ok=True)
    
    # 迁移核心文件
    core_files = [
        "config.py",
        "version_checker.py", 
        "downloader.py",
        "installer.py",
        "upgrade_manager.py",
        "upgrade_ui.py",
        "main.py",
        "startup_configurable.py",
        "upgrade_config.ini",
    ]
    
    print("\n📁 迁移核心文件...")
    for file in core_files:
        source_file = source_dir / file
        if source_file.exists():
            if file == "config.py":
                target_file = target_dir / "ai_nas_upgrade" / "config" / "settings.py"
            elif file in ["version_checker.py", "downloader.py", "installer.py", "upgrade_manager.py"]:
                target_file = target_dir / "ai_nas_upgrade" / "core" / file
            elif file == "upgrade_ui.py":
                target_file = target_dir / "ai_nas_upgrade" / "ui" / "web_ui.py"
            elif file == "main.py":
                target_file = target_dir / "ai_nas_upgrade" / "cli.py"
            elif file == "startup_configurable.py":
                target_file = target_dir / "scripts" / "startup.py"
            elif file == "upgrade_config.ini":
                target_file = target_dir / "config" / "upgrade.conf"
            else:
                target_file = target_dir / file
            
            # 确保目标目录存在
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 复制文件
            shutil.copy2(source_file, target_file)
            print(f"  ✅ {file} -> {target_file.relative_to(target_dir)}")
        else:
            print(f"  ⚠️  文件不存在: {file}")
    
    # 迁移文档文件
    doc_files = ["README.md", "USAGE.md"]
    print("\n📚 迁移文档文件...")
    for file in doc_files:
        source_file = source_dir / file
        if source_file.exists():
            if file == "README.md":
                # README.md已经存在，跳过
                continue
            elif file == "USAGE.md":
                target_file = target_dir / "docs" / "USAGE.md"
            else:
                target_file = target_dir / "docs" / file
            
            target_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, target_file)
            print(f"  ✅ {file} -> {target_file.relative_to(target_dir)}")
    
    # 创建__init__.py文件
    print("\n📦 创建包初始化文件...")
    init_files = [
        "ai_nas_upgrade/config/__init__.py",
        "ai_nas_upgrade/core/__init__.py", 
        "ai_nas_upgrade/ui/__init__.py",
        "ai_nas_upgrade/api/__init__.py",
        "ai_nas_upgrade/utils/__init__.py",
        "tests/__init__.py",
    ]
    
    for init_file in init_files:
        init_path = target_dir / init_file
        init_path.parent.mkdir(parents=True, exist_ok=True)
        init_path.write_text('"""Package initialization"""\n')
        print(f"  ✅ 创建: {init_file}")
    
    # 创建安装脚本
    print("\n🔧 创建安装脚本...")
    install_script = target_dir / "scripts" / "install.sh"
    install_script.write_text('''#!/bin/bash
# AI-NAS Upgrade System Installation Script

set -e

echo "🚀 Installing AI-NAS Upgrade System..."

# 检查Python版本
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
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
''')
    install_script.chmod(0o755)
    print(f"  ✅ 创建: scripts/install.sh")
    
    # 创建卸载脚本
    uninstall_script = target_dir / "scripts" / "uninstall.sh"
    uninstall_script.write_text('''#!/bin/bash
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
''')
    uninstall_script.chmod(0o755)
    print(f"  ✅ 创建: scripts/uninstall.sh")
    
    # 创建服务配置
    print("\n🔧 创建服务配置...")
    service_file = target_dir / "config" / "ai-nas-upgrade.service"
    service_file.write_text('''[Unit]
Description=AI-NAS Upgrade System
After=network.target

[Service]
Type=simple
User=ai-nas
Group=ai-nas
WorkingDirectory=/home/ai-nas/perfxlab/v5/ai-nas-upgrade
ExecStart=/home/ai-nas/perfxlab/v5/ai-nas-upgrade/venv/bin/python -m ai_nas_upgrade.ui.web_ui
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
''')
    print(f"  ✅ 创建: config/ai-nas-upgrade.service")
    
    print("\n🎉 迁移完成!")
    print(f"\n📁 新项目结构位于: {target_dir}")
    print("\n🚀 下一步:")
    print("  1. cd /home/ai-nas/perfxlab/v5/ai-nas-upgrade")
    print("  2. ./scripts/install.sh")
    print("  3. ai-nas-upgrade --help")

if __name__ == "__main__":
    migrate_project()
