#!/usr/bin/env python3
"""
萤石云截图服务运行脚本
"""

import sys
import os

def print_usage():
    print("萤石云截图服务")
    print("使用方法:")
    print("  python run.py start     - 启动截图服务")
    print("  python run.py test      - 运行系统诊断")
    print("  python run.py capture   - 手动截取一张图片")
    print("  python run.py monitor   - 监控服务状态")
    print()
    print("配置文件: config.py")
    print("日志文件: capture_service.log")
    print("截图保存目录: captures/")

def main():
    if len(sys.argv) < 2:
        print_usage()
        return
        
    command = sys.argv[1].lower()
    
    if command == "start":
        # 启动截图服务
        from start_service import main as start_main
        start_main()
        
    elif command == "test":
        # 运行诊断
        from service_monitor import ServiceMonitor
        monitor = ServiceMonitor()
        monitor.run_diagnostics()
        
    elif command == "capture":
        # 手动截图
        from service_monitor import ServiceMonitor
        monitor = ServiceMonitor()
        monitor.capture_single_image()
        
    elif command == "monitor":
        # 显示服务状态
        if os.path.exists("capture_service.log"):
            print("最近的日志:")
            with open("capture_service.log", "r", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines[-10:]:  # 显示最后10行
                    print(line.strip())
        else:
            print("未找到日志文件")
            
    else:
        print(f"未知命令: {command}")
        print_usage()

if __name__ == "__main__":
    main()
