#!/usr/bin/env python3
"""
AI-NAS 安全升级包分析工具
使用升级模块的配置来分析项目中哪些是本地数据，不应该被远程包覆盖
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入升级模块
from ai_nas_control.modules.upgrade.core.installer import Installer

def analyze_local_data():
    """使用升级模块的分析功能来分析AI-NAS项目中的本地数据"""
    
    try:
        # 使用升级模块的 Installer 类进行分析
        installer = Installer()
        result = installer.analyze_local_data()
        
        if result.get('success'):
            print("\n✅ 分析完成!")
            return 0
        else:
            print(f"\n❌ 分析失败: {result.get('error', '未知错误')}")
            return 1
            
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(analyze_local_data())
