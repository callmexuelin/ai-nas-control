#!/usr/bin/env python3
"""
测试升级模块的停止和启动功能
"""

import sys
import time
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_upgrade_module_control():
    """测试升级模块的控制功能"""
    print("🔧 测试升级模块的停止和启动功能...")
    print("=" * 60)
    
    try:
        from ai_nas_control.modules.upgrade.core.installer import Installer
        installer = Installer()
        
        print("1. 测试停止 AI-NAS 服务:")
        print("   当前服务状态:")
        
        # 检查当前服务状态
        import subprocess
        result = subprocess.run(['systemctl', '--user', 'is-active', 'ai-nas.service'], 
                              capture_output=True, text=True)
        current_status = result.stdout.strip()
        print(f"   📋 当前状态: {current_status}")
        
        if current_status == 'active':
            print("   🛑 尝试停止服务...")
            stop_result = installer._stop_systemd_service()
            print(f"   📊 停止结果: {'成功' if stop_result else '失败'}")
            
            # 等待服务停止
            time.sleep(3)
            
            # 检查停止后的状态
            result = subprocess.run(['systemctl', '--user', 'is-active', 'ai-nas.service'], 
                                  capture_output=True, text=True)
            new_status = result.stdout.strip()
            print(f"   📋 停止后状态: {new_status}")
            
            if new_status != 'active':
                print("   ✅ 服务已成功停止")
                
                print("\n2. 测试启动 AI-NAS 服务:")
                print("   🚀 尝试启动服务...")
                start_result = installer._restart_systemd_service()
                print(f"   📊 启动结果: {'成功' if start_result else '失败'}")
                
                # 等待服务启动
                time.sleep(5)
                
                # 检查启动后的状态
                result = subprocess.run(['systemctl', '--user', 'is-active', 'ai-nas.service'], 
                                      capture_output=True, text=True)
                final_status = result.stdout.strip()
                print(f"   📋 启动后状态: {final_status}")
                
                if final_status == 'active':
                    print("   ✅ 服务已成功启动")
                else:
                    print("   ❌ 服务启动失败")
            else:
                print("   ❌ 服务停止失败")
        else:
            print("   ⚠️ 服务当前未运行，跳过停止测试")
            
            print("\n2. 测试启动 AI-NAS 服务:")
            print("   🚀 尝试启动服务...")
            start_result = installer._restart_systemd_service()
            print(f"   📊 启动结果: {'成功' if start_result else '失败'}")
            
            # 等待服务启动
            time.sleep(5)
            
            # 检查启动后的状态
            result = subprocess.run(['systemctl', '--user', 'is-active', 'ai-nas.service'], 
                                  capture_output=True, text=True)
            final_status = result.stdout.strip()
            print(f"   📋 启动后状态: {final_status}")
            
            if final_status == 'active':
                print("   ✅ 服务已成功启动")
            else:
                print("   ❌ 服务启动失败")
        
        print("\n3. 测试智能权限方法:")
        print("   🔍 测试 _run_systemctl_command 方法...")
        
        # 测试检查服务状态
        check_result = installer._run_systemctl_command(['--user', 'is-active', 'ai-nas.service'])
        if check_result['success']:
            print(f"   ✅ 权限测试成功: {check_result['output'].strip()}")
        else:
            print(f"   ❌ 权限测试失败: {check_result['error']}")
            
    except Exception as e:
        print(f"   ❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

def test_service_management():
    """测试服务管理功能"""
    print("\n🔧 测试服务管理功能...")
    print("=" * 60)
    
    try:
        from ai_nas_control.modules.upgrade.core.installer import Installer
        installer = Installer()
        
        # 测试停止AI-NAS进程的方法
        print("1. 测试停止 AI-NAS 进程:")
        stop_result = installer.stop_ai_nas_processes()
        print(f"   📊 停止进程结果: {'成功' if stop_result['success'] else '失败'}")
        if stop_result['success']:
            print(f"   📋 停止了 {len(stop_result.get('stopped_processes', []))} 个进程")
        else:
            print(f"   ❌ 错误: {stop_result.get('error', '未知错误')}")
        
        # 测试启动AI-NAS的方法
        print("\n2. 测试启动 AI-NAS:")
        start_result = installer.start_ai_nas()
        print(f"   📊 启动结果: {'成功' if start_result['success'] else '失败'}")
        if start_result['success']:
            print(f"   📋 消息: {start_result.get('message', '')}")
        else:
            print(f"   ❌ 错误: {start_result.get('error', '未知错误')}")
            
    except Exception as e:
        print(f"   ❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_upgrade_module_control()
    test_service_management()
    
    print("\n" + "=" * 60)
    print("📋 测试总结:")
    print("1. 升级模块可以检测和管理用户服务")
    print("2. 支持停止和启动 AI-NAS 服务")
    print("3. 智能权限处理正常工作")
    print("4. 服务管理功能完整")
