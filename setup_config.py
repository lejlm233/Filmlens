#!/usr/bin/env python3
"""
Filmlens 配置初始化脚本

此脚本帮助开发者快速创建本地配置文件。
运行此脚本后，请编辑 Logic/config_local.py 填入你自己的配置值。

用法：
    python setup_config.py
"""

import os
import sys

def main():
    print("=" * 60)
    print("Filmlens 配置初始化")
    print("=" * 60)
    
    config_path = os.path.join("Logic", "config_local.py")
    example_path = os.path.join("Logic", "config_local.example.py")
    
    # 检查是否已存在配置文件
    if os.path.exists(config_path):
        print(f"\n配置文件已存在: {config_path}")
        response = input("是否覆盖？(y/N): ").strip().lower()
        if response != 'y':
            print("取消操作")
            return
    
    # 读取示例配置
    if not os.path.exists(example_path):
        print(f"错误：找不到示例配置文件 {example_path}")
        sys.exit(1)
    
    with open(example_path, 'r', encoding='utf-8') as f:
        config_content = f.read()
    
    # 写入配置
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    print(f"\n配置文件已创建: {config_path}")
    print("\n请编辑此文件，填入你自己的配置：")
    print("  - FILMLENS_API_BASE: 后端API地址")
    print("  - FILMLENS_WEB_BASE: 前端网页地址")
    print("  - FILMLENS_CONTACT_EMAIL: 联系邮箱")
    print("  - WEBDAV_DEFAULT_ADDR: WebDAV服务器地址（可选）")
    print("  - FILMLENS_XHS_URL: 小红书链接（可选）")
    print("\n或者设置环境变量（优先级更高）")

if __name__ == "__main__":
    main()
