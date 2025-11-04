from apscheduler.schedulers.background import BackgroundScheduler
from collector import MetricsCollector
from database import Database
from config import Config

class TaskScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.collector = MetricsCollector()
        self.db = Database()
    
    def start(self):
        """启动定时任务"""
        # 数据采集任务 - 每3秒执行一次（实时监控）
        self.scheduler.add_job(
            func=self.collect_metrics,
            trigger='interval',
            seconds=3,  # 3秒采集一次，平衡实时性和性能
            id='collect_metrics',
            name='采集监控数据',
            replace_existing=True
        )
        
        # 清理过期数据任务 - 每天凌晨3点执行
        self.scheduler.add_job(
            func=self.cleanup_old_data,
            trigger='cron',
            hour=3,
            minute=0,
            id='cleanup_data',
            name='清理过期数据',
            replace_existing=True
        )
        
        self.scheduler.start()
        print("定时任务已启动（采集间隔: 3秒）", flush=True)
    
    def stop(self):
        """停止定时任务"""
        self.scheduler.shutdown()
        print("定时任务已停止")
    
    def collect_metrics(self):
        """采集监控数据"""
        try:
            results = self.collector.collect_all()
            success_count = sum(1 for r in results if r['success'])
            print(f"数据采集完成: {success_count}/{len(results)} 成功", flush=True)
        except Exception as e:
            print(f"数据采集错误: {str(e)}", flush=True)
    
    def cleanup_old_data(self):
        """清理过期数据"""
        try:
            self.db.cleanup_old_data()
            print("过期数据清理完成")
        except Exception as e:
            print(f"数据清理错误: {str(e)}")
