import logging
import signal
import sys
import time
from datetime import datetime

from config import Config
from ezviz_api import EzvizAPI
from ffmpeg_manager import FFmpegManager
from reconnect_manager import ReconnectManager
from scheduler import TaskScheduler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('capture_service.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class CaptureService:
    def __init__(self):
        self.ezviz_api = EzvizAPI()
        self.devices = Config.load_devices()
        self.device_managers = {}  # 每个设备的管理器
        self.scheduler = TaskScheduler()
        self.is_running = False
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # 初始化设备管理器
        self._init_device_managers()
    
    def _init_device_managers(self):
        """初始化设备管理器"""
        logger.info(f"初始化 {len(self.devices)} 个设备的管理器")
        
        for device in self.devices:
            device_serial = device["deviceSerial"]
            
            # 为每个设备创建管理器
            ffmpeg_manager = FFmpegManager(device)
            reconnect_manager = ReconnectManager(self.ezviz_api, ffmpeg_manager)
            
            self.device_managers[device_serial] = {
                "device_info": device,
                "ffmpeg_manager": ffmpeg_manager,
                "reconnect_manager": reconnect_manager
            }
            
            logger.info(f"设备 {device_serial} ({device.get('name', '未命名')}) 管理器初始化完成")
        
    def start(self):
        """启动服务"""
        logger.info("=== 启动截图服务 ===")
        
        try:
            # 确保输出目录存在
            Config.ensure_output_dir()
            Config.ensure_config_dir()
            
            if not self.devices:
                logger.error("没有配置任何设备，服务启动失败")
                return False
            
            # 启动所有设备
            success_count = 0
            for device_serial, managers in self.device_managers.items():
                if self._start_device(device_serial):
                    success_count += 1
            
            if success_count == 0:
                logger.error("所有设备启动失败，服务启动失败")
                return False
            
            logger.info(f"成功启动 {success_count}/{len(self.devices)} 个设备")
            
            # 添加定时任务
            self.scheduler.add_task(
                "token_refresh",
                self.ezviz_api.refresh_token,
                3000  # 50分钟刷新一次token
            )
            
            self.scheduler.add_task(
                "status_report",
                self._report_status,
                300  # 5分钟报告一次状态
            )
            
            # 启动调度器
            logger.info("启动任务调度器...")
            self.scheduler.start()
            
            self.is_running = True
            logger.info("截图服务启动成功")
            
            # 主循环
            self._main_loop()
            
        except Exception as e:
            logger.error(f"启动服务时发生异常: {str(e)}")
            self.stop()
            return False
    
    def _start_device(self, device_serial):
        """启动单个设备"""
        managers = self.device_managers[device_serial]
        device_info = managers["device_info"]
        ffmpeg_manager = managers["ffmpeg_manager"]
        reconnect_manager = managers["reconnect_manager"]
        
        logger.info(f"启动设备 {device_serial} ({device_info.get('name', '未命名')})")
        
        try:
            # 获取流地址
            stream_url = self.ezviz_api.get_stream_url(
                device_serial=device_info["deviceSerial"],
                channel_no=device_info["channelNo"]
            )
            if not stream_url:
                logger.error(f"设备 {device_serial} 无法获取流地址")
                return False
            
            # 测试流连接
            if not ffmpeg_manager.test_stream_connection(stream_url):
                logger.error(f"设备 {device_serial} 流连接测试失败")
                return False
            
            # 启动流媒体连接
            if not ffmpeg_manager.start_stream(stream_url):
                logger.error(f"设备 {device_serial} 启动流连接失败")
                return False
            
            # 启动重连管理器
            reconnect_manager.start_monitoring()
            
            logger.info(f"设备 {device_serial} 启动成功")
            return True
            
        except Exception as e:
            logger.error(f"启动设备 {device_serial} 时发生异常: {str(e)}")
            return False
            
    def stop(self):
        """停止服务"""
        logger.info("=== 停止截图服务 ===")
        
        self.is_running = False
        
        # 停止调度器
        if hasattr(self, 'scheduler'):
            self.scheduler.stop()
        
        # 停止所有设备
        for device_serial, managers in self.device_managers.items():
            try:
                logger.info(f"停止设备 {device_serial}")
                
                reconnect_manager = managers["reconnect_manager"]
                ffmpeg_manager = managers["ffmpeg_manager"]
                
                reconnect_manager.stop_monitoring()
                ffmpeg_manager.stop_stream()
                
            except Exception as e:
                logger.error(f"停止设备 {device_serial} 时发生异常: {str(e)}")
            
        logger.info("截图服务已停止")
        
    def _main_loop(self):
        """主循环"""
        logger.info("进入主循环...")
        
        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("接收到中断信号")
        except Exception as e:
            logger.error(f"主循环中发生异常: {str(e)}")
        finally:
            self.stop()
            
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"接收到信号 {signum}，准备停止服务")
        self.is_running = False
        
    def _report_status(self):
        """报告服务状态"""
        try:
            status = self.get_status()
            active_devices = sum(1 for device in status['devices'] if device['stream_active'])
            total_devices = len(status['devices'])
            
            logger.info(f"服务状态报告: 活跃设备={active_devices}/{total_devices}")
            
            for device in status['devices']:
                if device['stream_active']:
                    logger.debug(f"设备 {device['device_serial']} 正常运行")
                else:
                    logger.warning(f"设备 {device['device_serial']} 连接异常，重试次数={device['retry_count']}")
                    
        except Exception as e:
            logger.error(f"报告状态时发生异常: {str(e)}")
            
    def get_status(self):
        """获取服务状态"""
        task_status = self.scheduler.get_task_status()
        
        devices_status = []
        for device_serial, managers in self.device_managers.items():
            reconnect_manager = managers["reconnect_manager"]
            device_info = managers["device_info"]
            
            connection_status = reconnect_manager.get_connection_status()
            
            device_status = {
                "device_serial": device_serial,
                "device_name": device_info.get("name", "未命名"),
                "location": device_info.get("location", ""),
                "stream_active": connection_status.get("is_stream_active", False),
                "retry_count": connection_status.get("retry_count", 0),
                "time_since_last_success": connection_status.get("time_since_last_success", 0)
            }
            devices_status.append(device_status)
        
        status = {
            "service_running": self.is_running,
            "total_devices": len(self.devices),
            "active_devices": sum(1 for device in devices_status if device['stream_active']),
            "devices": devices_status,
            "tasks": task_status,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return status
    
    def force_reconnect(self, device_serial=None):
        """强制重连"""
        if device_serial:
            # 重连指定设备
            if device_serial in self.device_managers:
                logger.info(f"执行设备 {device_serial} 手动重连")
                reconnect_manager = self.device_managers[device_serial]["reconnect_manager"]
                return reconnect_manager.force_reconnect()
            else:
                logger.error(f"设备 {device_serial} 不存在")
                return False
        else:
            # 重连所有设备
            logger.info("执行所有设备手动重连")
            success_count = 0
            for device_serial, managers in self.device_managers.items():
                reconnect_manager = managers["reconnect_manager"]
                if reconnect_manager.force_reconnect():
                    success_count += 1
            
            logger.info(f"成功重连 {success_count}/{len(self.device_managers)} 个设备")
            return success_count > 0

def main():
    """主函数"""
    logger.info("初始化截图服务...")
    
    service = CaptureService()
    
    try:
        service.start()
    except Exception as e:
        logger.error(f"服务运行时发生异常: {str(e)}")
    finally:
        logger.info("程序退出")
        sys.exit(0)

if __name__ == "__main__":
    main()
