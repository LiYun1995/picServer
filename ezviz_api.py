import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class EzvizAPI:
    def __init__(self):
        self.base_url = Config.BASE_URL
        self.app_key = Config.APP_KEY
        self.app_secret = Config.APP_SECRET
        self.access_token = None
    
    def get_token(self):
        """获取访问令牌"""
        url = f"{self.base_url}/token/get"
        
        data = {
            "appKey": self.app_key,
            "appSecret": self.app_secret
        }
        
        try:
            response = requests.post(url, data=data, timeout=10)
            response.raise_for_status()
            result = response.json()
            
            if result.get("code") == "200":
                self.access_token = result["data"]["accessToken"]
                logger.info("成功获取访问令牌")
                return self.access_token
            else:
                logger.error(f"获取令牌失败: {result.get('msg', '未知错误')}")
                return None
                
        except Exception as e:
            logger.error(f"获取令牌时发生异常: {str(e)}")
            return None
    
    def get_stream_url(self, device_serial=None, channel_no=None, protocol=None, 
                      expire_time=None, quality=None):
        """获取流媒体播放地址"""
        if not self.access_token:
            if not self.get_token():
                return None
        
        # 使用配置的默认值
        protocol = protocol or Config.PROTOCOL
        expire_time = expire_time or Config.EXPIRE_TIME
        quality = quality or Config.QUALITY
        
        # 设备信息必须提供
        if not device_serial or not channel_no:
            logger.error("设备序列号和通道号不能为空")
            return None
        
        url = f"{self.base_url}/v2/live/address/get"
        headers = {
            "Host": "open.ys7.com",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "accessToken": self.access_token,
            "deviceSerial": device_serial,
            "channelNo": channel_no,
            "protocol": protocol,
            "expireTime": expire_time,
            "quality": quality
        }
        
        try:
            response = requests.post(url, data=data, headers=headers, timeout=10)
            response.raise_for_status()
            result = response.json()
            
            if result.get("code") == "200":
                stream_url = result["data"]["url"]
                logger.info(f"成功获取流地址: {stream_url}")
                return stream_url
            else:
                error_msg = result.get("msg", "未知错误")
                logger.error(f"获取流地址失败: {error_msg}")
                
                # 如果是token过期，重新获取token并重试
                if "token" in error_msg.lower() or "令牌" in error_msg:
                    logger.info("令牌可能已过期，尝试重新获取")
                    if self.get_token():
                        return self.get_stream_url(device_serial, channel_no, 
                                                 protocol, expire_time, quality)
                
                return None
                
        except Exception as e:
            logger.error(f"获取流地址时发生异常: {str(e)}")
            return None
    
    def refresh_token(self):
        """刷新访问令牌"""
        logger.info("刷新访问令牌")
        return self.get_token()
