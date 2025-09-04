import time
import logging
import threading
from config import Config

logger = logging.getLogger(__name__)

class ReconnectManager:
    def __init__(self, ezviz_api, ffmpeg_manager):
        self.ezviz_api = ezviz_api
        self.ffmpeg_manager = ffmpeg_manager
        self.device_serial = ffmpeg_manager.device_serial
        self.device_info = ffmpeg_manager.device_info
        self.retry_count = 0
        self.max_retry = Config.MAX_RETRY
        self.retry_delay = Config.RETRY_DELAY
        self.is_running = False
        self.monitor_thread = None
        self.last_successful_time = time.time()
        
    def start_monitoring(self):
        """开始监控连接状态"""
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info(f"设备 {self.device_serial} 开始监控连接状态")
    
    def stop_monitoring(self):
        """停止监控"""
        self.is_running = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        logger.info(f"设备 {self.device_serial} 停止监控连接状态")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.is_running:
            try:
                # 检查流是否活跃
                if not self.ffmpeg_manager.is_stream_active():
                    logger.warning(f"设备 {self.device_serial} 检测到流连接断开，尝试重连")
                    self._attempt_reconnect()
                
                # 更新最后成功时间
                if self.ffmpeg_manager.is_stream_active():
                    self.last_successful_time = time.time()
                    self.retry_count = 0  # 重置重试计数
                
                time.sleep(10)  # 每10秒检查一次
                
            except Exception as e:
                logger.error(f"监控循环中发生异常: {str(e)}")
                time.sleep(5)
    
    def _attempt_reconnect(self):
        """尝试重连"""
        if self.retry_count >= self.max_retry:
            logger.error(f"设备 {self.device_serial} 已达到最大重试次数 {self.max_retry}，停止重试")
            return False
        
        self.retry_count += 1
        logger.info(f"设备 {self.device_serial} 开始第 {self.retry_count} 次重连尝试")
        
        # 停止当前流
        self.ffmpeg_manager.stop_stream()
        
        # 等待重试延迟
        time.sleep(self.retry_delay)
        
        # 获取新的流地址
        stream_url = self.ezviz_api.get_stream_url(
            device_serial=self.device_info["deviceSerial"],
            channel_no=self.device_info["channelNo"]
        )
        if not stream_url:
            logger.error(f"设备 {self.device_serial} 获取流地址失败，重连失败")
            return False
        
        # 测试新的流连接
        if not self.ffmpeg_manager.test_stream_connection(stream_url):
            logger.error(f"设备 {self.device_serial} 流连接测试失败，重连失败")
            return False
        
        # 开始新的流连接
        if self.ffmpeg_manager.start_stream(stream_url):
            logger.info(f"设备 {self.device_serial} 重连成功")
            self.retry_count = 0
            return True
        else:
            logger.error(f"设备 {self.device_serial} 启动流连接失败，重连失败")
            return False
    
    def force_reconnect(self):
        """强制重连"""
        logger.info(f"设备 {self.device_serial} 执行强制重连")
        self.retry_count = 0  # 重置重试计数
        return self._attempt_reconnect()
    
    def get_connection_status(self):
        """获取连接状态信息"""
        status = {
            "is_running": self.is_running,
            "is_stream_active": self.ffmpeg_manager.is_stream_active(),
            "retry_count": self.retry_count,
            "last_successful_time": self.last_successful_time,
            "time_since_last_success": time.time() - self.last_successful_time
        }
        return status
