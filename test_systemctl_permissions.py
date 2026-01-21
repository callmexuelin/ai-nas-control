#!/usr/bin/env python3
"""
测试 systemctl 直接执行权限
"""

import subprocess
import sys

def test_systemctl_permissions():
    """测试 systemctl 直接执行权限"""
    print("🔍 测试 systemctl 直接执行权限...")
    print("=" * 50)
    
    # 测试命令列表
    test_commands = [
        ['systemctl', '--user', 'is-active', 'ai-nas.service'],
        ['systemctl', '--user', 'list-unit-files', 'ai-nas.service'],
        ['systemctl', 'is-active', 'ai-nas.service'],
        ['systemctl', 'list-unit-files', 'ai-nas.service'],
    ]
    
    print("1. 测试用户服务权限:")
    for cmd in test_commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print(f"   ✅ {' '.join(cmd)}: 成功")
                print(f"      输出: {result.stdout.strip()}")
            else:
                print(f"   ❌ {' '.join(cmd)}: 失败 - {result.stderr.strip()}")
        except Exception as e:
            print(f"   ❌ {' '.join(cmd)}: 异常 - {e}")
    
    print("\n2. 测试升级模块权限:")
    try:
        from ai_nas_control.modules.upgrade.core.installer import Installer
        installer = Installer()
        
        # 测试智能权限方法
        result = installer._run_systemctl_command(['--user', 'is-active', 'ai-nas.service'])
        if result['success']:
            print(f"   ✅ 升级模块权限测试: 成功")
            print(f"      输出: {result['output'].strip()}")
        else:
            print(f"   ❌ 升级模块权限测试: 失败 - {result['error']}")
            
    except Exception as e:
        print(f"   ❌ 升级模块权限测试: 异常 - {e}")
    
    print("\n3. 检查当前用户权限:")
    try:
        result = subprocess.run(['groups'], capture_output=True, text=True)
        if result.returncode == 0:
            groups = result.stdout.strip()
            print(f"   📋 用户组: {groups}")
            if 'systemd-journal' in groups:
                print("   ✅ 用户在 systemd-journal 组中")
            else:
                print("   ❌ 用户不在 systemd-journal 组中")
                
            if 'adm' in groups:
                print("   ✅ 用户在 adm 组中")
            else:
                print("   ❌ 用户不在 adm 组中")
    except Exception as e:
        print(f"   ❌ 检查用户组失败: {e}")

if __name__ == '__main__':
    test_systemctl_permissions()
    
    print("\n" + "=" * 50)
    print("📋 权限配置建议:")
    print("1. 推荐使用用户服务 (systemctl --user)")
    print("2. 将用户添加到 systemd-journal 组")
    print("3. 配置 Polkit 规则允许管理特定服务")
    print("4. 确保服务名称正确")
