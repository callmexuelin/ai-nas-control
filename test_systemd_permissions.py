#!/usr/bin/env python3
"""
测试 systemd 权限配置
"""

import subprocess
import sys

def test_systemctl_permissions():
    """测试 systemctl 权限"""
    print("🔍 测试 systemd 权限配置...")
    print("=" * 50)
    
    # 测试命令列表
    test_commands = [
        ['systemctl', 'is-active', 'ai-nas.service'],
        ['systemctl', 'list-unit-files', 'ai-nas.service'],
        ['systemctl', 'status', 'ai-nas.service'],
    ]
    
    print("1. 测试直接执行 systemctl 命令:")
    for cmd in test_commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print(f"   ✅ {cmd[1]} {cmd[2]}: 成功")
            else:
                print(f"   ❌ {cmd[1]} {cmd[2]}: 失败 - {result.stderr.strip()}")
        except Exception as e:
            print(f"   ❌ {cmd[1]} {cmd[2]}: 异常 - {e}")
    
    print("\n2. 测试 sudo systemctl 命令:")
    sudo_commands = [
        ['sudo', 'systemctl', 'is-active', 'ai-nas.service'],
        ['sudo', 'systemctl', 'list-unit-files', 'ai-nas.service'],
    ]
    
    for cmd in sudo_commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                print(f"   ✅ sudo {cmd[2]} {cmd[3]}: 成功")
            else:
                print(f"   ❌ sudo {cmd[2]} {cmd[3]}: 失败 - {result.stderr.strip()}")
        except Exception as e:
            print(f"   ❌ sudo {cmd[2]} {cmd[3]}: 异常 - {e}")
    
    print("\n3. 测试升级模块的智能权限:")
    try:
        from ai_nas_control.modules.upgrade.core.installer import Installer
        installer = Installer()
        
        # 测试智能权限方法
        result = installer._run_systemctl_command(['is-active', 'ai-nas.service'])
        if result['success']:
            print(f"   ✅ 智能权限测试: 成功")
            print(f"      输出: {result['output'].strip()}")
        else:
            print(f"   ❌ 智能权限测试: 失败 - {result['error']}")
            
    except Exception as e:
        print(f"   ❌ 智能权限测试: 异常 - {e}")
    
    print("\n4. 检查当前用户权限:")
    try:
        result = subprocess.run(['groups'], capture_output=True, text=True)
        if result.returncode == 0:
            groups = result.stdout.strip()
            print(f"   📋 用户组: {groups}")
            if 'sudo' in groups:
                print("   ✅ 用户在 sudo 组中")
            else:
                print("   ❌ 用户不在 sudo 组中")
    except Exception as e:
        print(f"   ❌ 检查用户组失败: {e}")

def test_service_management():
    """测试服务管理功能"""
    print("\n🔧 测试服务管理功能...")
    print("=" * 50)
    
    try:
        from ai_nas_control.modules.upgrade.core.installer import Installer
        installer = Installer()
        
        # 测试停止服务
        print("1. 测试停止 systemd 服务:")
        stop_result = installer._stop_systemd_service()
        print(f"   结果: {'成功' if stop_result else '失败'}")
        
        # 测试重启服务
        print("2. 测试重启 systemd 服务:")
        restart_result = installer._restart_systemd_service()
        print(f"   结果: {'成功' if restart_result else '失败'}")
        
    except Exception as e:
        print(f"   ❌ 服务管理测试失败: {e}")

if __name__ == '__main__':
    test_systemctl_permissions()
    test_service_management()
    
    print("\n" + "=" * 50)
    print("📋 权限配置建议:")
    print("1. 如果直接执行失败，配置无密码 sudo")
    print("2. 如果 sudo 需要密码，考虑使用 pkexec")
    print("3. 确保服务名称正确（ai-nas.service）")
    print("4. 检查用户是否在 sudo 组中")
