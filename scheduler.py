import threading
import time
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class TaskScheduler:
    def __init__(self):
        self.tasks = []
        self.is_running = False
        self.scheduler_thread = None
        
    def add_task(self, name, func, interval, *args, **kwargs):
        """添加定时任务
        
        Args:
            name: 任务名称
            func: 要执行的函数
            interval: 执行间隔（秒）
            *args, **kwargs: 函数参数
        """
        task = {
            "name": name,
            "func": func,
            "interval": interval,
            "args": args,
            "kwargs": kwargs,
            "last_run": 0,
            "run_count": 0,
            "error_count": 0
        }
        self.tasks.append(task)
        logger.info(f"添加定时任务: {name}, 间隔: {interval}秒")
        
    def remove_task(self, name):
        """移除定时任务"""
        self.tasks = [task for task in self.tasks if task["name"] != name]
        logger.info(f"移除定时任务: {name}")
        
    def start(self):
        """开始调度器"""
        if self.is_running:
            logger.warning("调度器已在运行")
            return
            
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        logger.info("定时任务调度器已启动")
        
    def stop(self):
        """停止调度器"""
        self.is_running = False
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        logger.info("定时任务调度器已停止")
        
    def _scheduler_loop(self):
        """调度循环"""
        while self.is_running:
            current_time = time.time()
            
            for task in self.tasks:
                try:
                    # 检查是否到了执行时间
                    if current_time - task["last_run"] >= task["interval"]:
                        logger.debug(f"执行定时任务: {task['name']}")
                        
                        # 执行任务
                        try:
                            task["func"](*task["args"], **task["kwargs"])
                            task["run_count"] += 1
                            task["last_run"] = current_time
                            logger.debug(f"任务 {task['name']} 执行成功")
                        except Exception as e:
                            task["error_count"] += 1
                            logger.error(f"任务 {task['name']} 执行失败: {str(e)}")
                            
                except Exception as e:
                    logger.error(f"调度任务 {task['name']} 时发生异常: {str(e)}")
            
            time.sleep(1)  # 每秒检查一次
            
    def get_task_status(self):
        """获取所有任务状态"""
        status = []
        current_time = time.time()
        
        for task in self.tasks:
            task_status = {
                "name": task["name"],
                "interval": task["interval"],
                "run_count": task["run_count"],
                "error_count": task["error_count"],
                "last_run": datetime.fromtimestamp(task["last_run"]).strftime("%Y-%m-%d %H:%M:%S") if task["last_run"] > 0 else "从未运行",
                "next_run": datetime.fromtimestamp(task["last_run"] + task["interval"]).strftime("%Y-%m-%d %H:%M:%S") if task["last_run"] > 0 else "立即",
                "time_until_next": max(0, task["last_run"] + task["interval"] - current_time)
            }
            status.append(task_status)
            
        return status
