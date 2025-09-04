#!/usr/bin/env python3
"""
萤石云截图服务监控脚本
用于检查服务状态和手动操作
"""

import os
import sys
import json
import time
from datetime import datetime

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from ezviz_api import EzvizAPI
from ffmpeg_manager import FFmpegManager

class ServiceMonitor:
    def __init__(self):
        self.ezviz_api = EzvizAPI()
        self.devices = Config.load_devices()
        
    def check_ezviz_connection(self):
        """检查萤石云连接"""
        print("检查萤石云连接...")
        token = self.ezviz_api.get_token()
        if token:
            print(f"✓ 萤石云连接正常，Token: {token[:20]}...")
            return True
        else:
            print("✗ 萤石云连接失败")
            return False
            
    def check_stream_url(self):
        """检查流地址获取"""
        print("检查流地址获取...")
        success_count = 0
        
        for device in self.devices:
            device_serial = device["deviceSerial"]
            print(f"检查设备 {device_serial}...")
            
            stream_url = self.ezviz_api.get_stream_url(
                device_serial=device["deviceSerial"],
                channel_no=device["channelNo"]
            )
            
            if stream_url:
                print(f"  ✓ 设备 {device_serial} 流地址获取成功")
                success_count += 1
            else:
                print(f"  ✗ 设备 {device_serial} 流地址获取失败")
        
        if success_count > 0:
            print(f"✓ {success_count}/{len(self.devices)} 个设备流地址获取成功")
            return True
        else:
            print("✗ 所有设备流地址获取失败")
            return False
            
    def test_ffmpeg(self):
        """测试ffmpeg"""
        print("测试ffmpeg安装...")
        try:
            import subprocess
            result = subprocess.run(["ffmpeg", "-version"], 
                                 capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                print(f"✓ ffmpeg已安装: {version_line}")
                return True
            else:
                print("✗ ffmpeg未正确安装")
                return False
        except FileNotFoundError:
            print("✗ 找不到ffmpeg命令")
            return False
        except Exception as e:
            print(f"✗ 测试ffmpeg时发生错误: {str(e)}")
            return False
            
    def test_stream_connection(self):
        """测试流连接"""
        print("测试流连接...")
        success_count = 0
        
        for device in self.devices:
            device_serial = device["deviceSerial"]
            print(f"测试设备 {device_serial} 流连接...")
            
            # 获取流地址
            stream_url = self.ezviz_api.get_stream_url(
                device_serial=device["deviceSerial"],
                channel_no=device["channelNo"]
            )
            
            if not stream_url:
                print(f"  ✗ 设备 {device_serial} 无法获取流地址")
                continue
            
            # 创建临时ffmpeg管理器进行测试
            ffmpeg_manager = FFmpegManager(device)
            if ffmpeg_manager.test_stream_connection(stream_url):
                print(f"  ✓ 设备 {device_serial} 流连接测试成功")
                success_count += 1
            else:
                print(f"  ✗ 设备 {device_serial} 流连接测试失败")
        
        if success_count > 0:
            print(f"✓ {success_count}/{len(self.devices)} 个设备流连接测试成功")
            return True
        else:
            print("✗ 所有设备流连接测试失败")
            return False
            
    def check_output_directory(self):
        """检查输出目录"""
        print(f"检查输出目录: {Config.OUTPUT_DIR}")
        if os.path.exists(Config.OUTPUT_DIR):
            files = os.listdir(Config.OUTPUT_DIR)
            print(f"✓ 输出目录存在，包含 {len(files)} 个文件")
            
            # 显示最近的截图文件
            if files:
                image_files = [f for f in files if f.endswith(('.jpg', '.jpeg', '.png'))]
                if image_files:
                    image_files.sort(reverse=True)
                    print(f"  最新截图: {image_files[0]}")
            return True
        else:
            print(f"✗ 输出目录不存在")
            return False
            
    def run_diagnostics(self):
        """运行完整诊断"""
        print("=== 萤石云截图服务诊断 ===")
        print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        results = {}
        
        # 检查萤石云连接
        results['ezviz_connection'] = self.check_ezviz_connection()
        print()
        
        # 测试ffmpeg
        results['ffmpeg'] = self.test_ffmpeg()
        print()
        
        # 检查流地址
        results['stream_url'] = self.check_stream_url()
        print()
        
        # 测试流连接
        results['stream_connection'] = self.test_stream_connection()
        print()
            
        # 检查输出目录
        results['output_directory'] = self.check_output_directory()
        print()
        
        # 总结
        success_count = sum(1 for v in results.values() if v)
        total_count = len(results)
        
        print("=== 诊断结果 ===")
        if success_count == total_count:
            print("✓ 所有检查项目通过，服务应该能正常运行")
        else:
            print(f"✗ {total_count - success_count} 个检查项目失败，请修复后重试")
            
        return results
        
    def capture_single_image(self, device_serial=None):
        """手动截取单张图片"""
        print("=== 手动截图测试 ===")
        
        # 确保输出目录存在
        Config.ensure_output_dir()
        
        devices_to_capture = []
        if device_serial:
            # 截取指定设备
            device = next((d for d in self.devices if d["deviceSerial"] == device_serial), None)
            if device:
                devices_to_capture = [device]
            else:
                print(f"✗ 设备 {device_serial} 不存在")
                return False
        else:
            # 截取所有设备
            devices_to_capture = self.devices
        
        success_count = 0
        for device in devices_to_capture:
            device_serial = device["deviceSerial"]
            print(f"设备 {device_serial} 正在截图...")
            
            # 获取流地址
            stream_url = self.ezviz_api.get_stream_url(
                device_serial=device["deviceSerial"],
                channel_no=device["channelNo"]
            )
            
            if not stream_url:
                print(f"  ✗ 设备 {device_serial} 无法获取流地址")
                continue
            
            # 生成13位unix毫秒时间戳
            timestamp_ms = int(time.time() * 1000)
            output_file = os.path.join(Config.OUTPUT_DIR, f"{device_serial}_{timestamp_ms}_orignPicture.jpg")
            
            import subprocess
            cmd = [
                "ffmpeg", "-y", "-i", stream_url, "-ss", "0", "-vframes", "1", 
                "-q:v", "2", "-loglevel", "error", output_file
            ]
            
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0 and os.path.exists(output_file):
                    file_size = os.path.getsize(output_file)
                    print(f"  ✓ 设备 {device_serial} 截图成功: {output_file} ({file_size} bytes)")
                    success_count += 1
                else:
                    print(f"  ✗ 设备 {device_serial} 截图失败: {result.stderr}")
            except Exception as e:
                print(f"  ✗ 设备 {device_serial} 截图时发生异常: {str(e)}")
        
        print(f"截图完成: {success_count}/{len(devices_to_capture)} 个设备成功")
        return success_count > 0

def main():
    monitor = ServiceMonitor()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "test":
            monitor.run_diagnostics()
        elif command == "capture":
            monitor.capture_single_image()
        elif command == "check":
            monitor.check_ezviz_connection()
        else:
            print("可用命令:")
            print("  test     - 运行完整诊断")
            print("  capture  - 手动截取一张图片")
            print("  check    - 检查萤石云连接")
    else:
        monitor.run_diagnostics()

if __name__ == "__main__":
    main()
