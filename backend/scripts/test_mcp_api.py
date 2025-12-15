#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试MCP状态API接口
"""

import requests
import json
import time

def test_mcp_stats_api():
    """测试MCP状态API"""
    base_url = "http://localhost:7880"
    
    print("🧪 测试MCP状态API接口...")
    
    try:
        # 测试MCP状态接口
        response = requests.get(f"{base_url}/api/boss/mcp/stats", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ MCP状态API调用成功")
            print(f"📊 状态信息:")
            print(f"  - 服务状态: {data.get('status', 'unknown')}")
            print(f"  - 是否初始化: {data.get('initialized', False)}")
            print(f"  - 客户端连接: {data.get('client_connected', False)}")
            print(f"  - 工具数量: {data.get('tools_count', 0)}")
            print(f"  - 配置文件存在: {data.get('config_exists', False)}")
            print(f"  - 时间戳: {data.get('timestamp', 'unknown')}")
            
            # 显示工具列表
            tools = data.get('tools', [])
            if tools:
                print(f"🔧 可用工具 ({len(tools)}个):")
                for tool in tools:
                    print(f"  - {tool.get('name', 'unknown')}: {tool.get('description', '无描述')}")
            else:
                print("⚠️  未找到可用工具")
            
            # 显示BOSS操作映射
            boss_ops = data.get('boss_operations', [])
            if boss_ops:
                print(f"🎯 BOSS操作映射 ({len(boss_ops)}个):")
                for op in boss_ops:
                    print(f"  - {op}")
            
            return True
            
        else:
            print(f"❌ API调用失败: {response.status_code}")
            print(f"错误信息: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务器，请确保后端服务正在运行")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False

def test_health_check():
    """测试通用健康检查"""
    base_url = "http://localhost:7880"
    
    print("\n🏥 测试通用健康检查...")
    
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 通用健康检查: {data.get('status', 'unknown')}")
            return True
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 健康检查失败: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 开始测试MCP相关API接口...\n")
    
    # 测试通用健康检查
    health_ok = test_health_check()
    
    # 测试MCP状态接口
    mcp_ok = test_mcp_stats_api()
    
    print(f"\n📋 测试结果:")
    print(f"  - 通用健康检查: {'✅ 通过' if health_ok else '❌ 失败'}")
    print(f"  - MCP状态接口: {'✅ 通过' if mcp_ok else '❌ 失败'}")
    
    if health_ok and mcp_ok:
        print("\n🎉 所有测试通过！")
    else:
        print("\n⚠️  部分测试失败，请检查服务状态")
