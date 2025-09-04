import os
import json

class Config:
    # 萤石云配置
    APP_KEY = "90f36802fa054507ac5ff18cc0a74375"
    APP_SECRET = "e5e29c21aed36b55d41851c3e47433d9"
    BASE_URL = "https://open.ys7.com/api/lapp"
    
    # 流配置
    PROTOCOL = 4  # 4-flv
    EXPIRE_TIME = 3600  # 1小时
    QUALITY = 2  # 2-流畅（子码流）
    
    # 截图配置
    CAPTURE_INTERVAL = 30  # 截图间隔（秒）
    OUTPUT_DIR = "captures"  # 保存目录
    IMAGE_FORMAT = "jpg"  # 图片格式
    
    # 重连配置
    MAX_RETRY = 5  # 最大重试次数
    RETRY_DELAY = 10  # 重试延迟（秒）
    STREAM_TIMEOUT = 30  # 流超时（秒）
    
    # ffmpeg配置
    FFMPEG_LOG_LEVEL = "error"  # ffmpeg日志级别
    
    # 设备配置文件路径
    DEVICES_CONFIG_PATH = "config/devices.json"
    
    @classmethod
    def load_devices(cls):
        """加载设备配置"""
        try:
            if os.path.exists(cls.DEVICES_CONFIG_PATH):
                with open(cls.DEVICES_CONFIG_PATH, 'r', encoding='utf-8') as f:
                    devices = json.load(f)
                return devices
            else:
                # 默认设备配置
                return [
                    {
                        "deviceSerial": "FF6911296",
                        "channelNo": 1,
                        "name": "默认设备",
                        "description": "",
                        "location": ""
                    }
                ]
        except Exception as e:
            print(f"加载设备配置失败: {str(e)}")
            return []
    
    @classmethod
    def ensure_output_dir(cls):
        """确保输出目录存在"""
        if not os.path.exists(cls.OUTPUT_DIR):
            os.makedirs(cls.OUTPUT_DIR)
    
    @classmethod
    def ensure_config_dir(cls):
        """确保配置目录存在"""
        config_dir = os.path.dirname(cls.DEVICES_CONFIG_PATH)
        if not os.path.exists(config_dir):
            os.makedirs(config_dir)
