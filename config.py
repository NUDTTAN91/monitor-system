import os

class Config:
    # 基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # 数据库配置
    DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'data', 'monitor.db')
    
    # 数据采集配置
    COLLECT_INTERVAL = 10  # 数据采集间隔（秒）
    
    # 默认告警阈值
    DEFAULT_CPU_THRESHOLD = 80
    DEFAULT_MEM_THRESHOLD = 85
    DEFAULT_DISK_THRESHOLD = 90
    
    # 历史数据保留策略（天）
    DATA_RETENTION_OPTIONS = [7, 30, 90, -1]  # -1 表示不限制
    DEFAULT_DATA_RETENTION = 30
    
    # 加密密钥（用于密码加密）
    ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY') or 'encryption-key-change-in-production'
