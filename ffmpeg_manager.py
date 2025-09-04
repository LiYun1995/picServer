import subprocess
import threading
import time
import os
import logging
from datetime import datetime
from config import Config

logger = logging.getLogger(__name__)

class FFmpegManager:
    def __init__(self, device_info):
        self.process = None
        self.stream_url = None
        self.is_running = False
        self.capture_thread = None
        self.last_capture_time = 0
        self.device_info = device_info
        self.device_serial = device_info["deviceSerial"]
        
    def start_stream(self, stream_url):
        """开始流媒体连接"""
        self.stream_url = stream_url
        self.is_running = True
        
        # 确保输出目录存在
        Config.ensure_output_dir()
        
        logger.info(f"设备 {self.device_serial} 开始连接流: {stream_url}")
        
        # 启动截图线程
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        
        return True
    
    def stop_stream(self):
        """停止流媒体连接"""
        logger.info(f"设备 {self.device_serial} 停止流连接")
        self.is_running = False
        
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            except Exception as e:
                logger.error(f"停止ffmpeg进程时发生错误: {str(e)}")
            finally:
                self.process = None
        
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=5)
    
    def _capture_loop(self):
        """截图循环"""
        while self.is_running:
            try:
                current_time = time.time()
                
                # 检查是否到了截图时间
                if current_time - self.last_capture_time >= Config.CAPTURE_INTERVAL:
                    success = self._capture_image()
                    if success:
                        self.last_capture_time = current_time
                    else:
                        logger.warning(f"设备 {self.device_serial} 截图失败，等待下一次尝试")
                
                time.sleep(1)  # 每秒检查一次
                
            except Exception as e:
                logger.error(f"截图循环中发生异常: {str(e)}")
                time.sleep(5)
    
    def _capture_image(self):
        """执行单次截图"""
        if not self.stream_url:
            logger.error(f"设备 {self.device_serial} 流地址为空")
            return False
        
        # 生成13位unix毫秒时间戳
        timestamp_ms = int(time.time() * 1000)
        output_file = os.path.join(Config.OUTPUT_DIR, f"{self.device_serial}_{timestamp_ms}_orignPicture.{Config.IMAGE_FORMAT}")
        
        # ffmpeg命令
        cmd = [
            "ffmpeg",
            "-y",  # 覆盖输出文件
            "-i", self.stream_url,  # 输入流
            "-ss", "0",  # 从开始位置截取
            "-vframes", "1",  # 只截取一帧
            "-q:v", "2",  # 高质量
            "-loglevel", Config.FFMPEG_LOG_LEVEL,
            "-timeout", str(Config.STREAM_TIMEOUT * 1000000),  # 超时时间（微秒）
            output_file
        ]
        
        try:
            logger.debug(f"执行ffmpeg命令: {' '.join(cmd)}")
            
            # 执行ffmpeg命令
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=Config.STREAM_TIMEOUT + 10
            )
            
            if result.returncode == 0:
                if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                    logger.info(f"设备 {self.device_serial} 截图成功: {output_file}")
                    return True
                else:
                    logger.error(f"设备 {self.device_serial} 截图文件不存在或为空")
                    return False
            else:
                logger.error(f"设备 {self.device_serial} ffmpeg执行失败: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"设备 {self.device_serial} ffmpeg执行超时")
            return False
        except FileNotFoundError:
            logger.error(f"设备 {self.device_serial} 找不到ffmpeg命令，请确保已安装并添加到PATH")
            return False
        except Exception as e:
            logger.error(f"设备 {self.device_serial} 执行ffmpeg时发生异常: {str(e)}")
            return False
    
    def test_stream_connection(self, stream_url):
        """测试流连接是否正常"""
        cmd = [
            "ffmpeg",
            "-i", stream_url,
            "-t", "1",  # 只测试1秒
            "-f", "null",
            "-",
            "-loglevel", "error",
            "-timeout", str(Config.STREAM_TIMEOUT * 1000000)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=Config.STREAM_TIMEOUT + 5
            )
            
            if result.returncode == 0:
                logger.info(f"设备 {self.device_serial} 流连接测试成功")
                return True
            else:
                logger.error(f"设备 {self.device_serial} 流连接测试失败: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"设备 {self.device_serial} 流连接测试超时")
            return False
        except Exception as e:
            logger.error(f"设备 {self.device_serial} 测试流连接时发生异常: {str(e)}")
            return False
    
    def is_stream_active(self):
        """检查流是否活跃"""
        return self.is_running and self.stream_url is not None
