#!/usr/bin/env python3
"""
生成服务文件脚本
从配置文件中读取路径，生成正确的服务文件
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ai_nas_control.modules.upgrade.config.settings import UpgradeConfig
from main import generate_service_file_content

def generate_service_file():
    """生成服务文件"""
    try:
        # 加载配置
        config = UpgradeConfig()
        
        # 生成升级服务文件
        upgrade_service_content = generate_service_file_content('upgrade', config)
        upgrade_service_file = project_root / "config" / "ai-nas-upgrade.service"
        
        with open(upgrade_service_file, 'w', encoding='utf-8') as f:
            f.write(upgrade_service_content)
        
        print(f"✅ 升级服务文件已生成: {upgrade_service_file}")
        print(f"   WorkingDirectory: {config.ai_nas_control_root}")
        print(f"   Python: {config.python_executable}")
        
        # 生成主服务文件
        main_service_content = generate_service_file_content('main', config)
        main_service_file = project_root / "config" / "ai-nas.service"
        
        with open(main_service_file, 'w', encoding='utf-8') as f:
            f.write(main_service_content)
        
        print(f"✅ 主服务文件已生成: {main_service_file}")
        print(f"   WorkingDirectory: {config.ai_nas_root}")
        print(f"   StartScript: {config.ai_nas_start_script}")
        
        return True
        
    except Exception as e:
        print(f"❌ 生成服务文件失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = generate_service_file()
    sys.exit(0 if success else 1)

