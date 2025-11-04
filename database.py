import sqlite3
import os
import sqlite3
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
import base64
from config import Config

class Database:
    def __init__(self):
        self.db_path = Config.DATABASE_PATH
        self._ensure_db_dir()
        self._init_encryption()
        self.init_db()
    
    def _ensure_db_dir(self):
        """确保数据库目录存在"""
        db_dir = os.path.dirname(self.db_path)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir)
    
    def _init_encryption(self):
        """初始化加密器"""
        key = Config.ENCRYPTION_KEY.encode()
        key = base64.urlsafe_b64encode(key.ljust(32)[:32])
        self.cipher = Fernet(key)
    
    def encrypt_password(self, password):
        """加密密码"""
        return self.cipher.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password):
        """解密密码"""
        return self.cipher.decrypt(encrypted_password.encode()).decode()
    
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """初始化数据库表"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 主机表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS hosts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip TEXT UNIQUE NOT NULL,
                port INTEGER DEFAULT 22,
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                description TEXT,
                cpu_threshold INTEGER DEFAULT 80,
                mem_threshold INTEGER DEFAULT 85,
                disk_threshold INTEGER DEFAULT 90,
                status TEXT DEFAULT 'unknown',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 监控数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host_id INTEGER NOT NULL,
                cpu_usage REAL,
                mem_total INTEGER,
                mem_used INTEGER,
                mem_usage REAL,
                disk_total INTEGER,
                disk_used INTEGER,
                disk_usage REAL,
                load_avg TEXT,
                uptime TEXT,
                net_bytes_recv INTEGER DEFAULT 0,
                net_bytes_sent INTEGER DEFAULT 0,
                net_speed_down REAL DEFAULT 0,
                net_speed_up REAL DEFAULT 0,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
            )
        ''')
        
        # 告警表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host_id INTEGER NOT NULL,
                alert_type TEXT NOT NULL,
                threshold REAL NOT NULL,
                current_value REAL NOT NULL,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
            )
        ''')
        
        # 系统设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT NOT NULL
            )
        ''')
        
        # 主机状态变更记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS host_status_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host_id INTEGER NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
            )
        ''')
        
        # 插入默认设置
        cursor.execute('''
            INSERT OR IGNORE INTO settings (key, value) 
            VALUES ('data_retention_days', ?)
        ''', (str(Config.DEFAULT_DATA_RETENTION),))
        
        conn.commit()
        conn.close()
    
    # 主机管理
    def add_host(self, ip, username, password, port=22, description='', 
                 cpu_threshold=None, mem_threshold=None, disk_threshold=None):
        """添加主机"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        encrypted_pwd = self.encrypt_password(password)
        
        cursor.execute('''
            INSERT INTO hosts (ip, port, username, password, description,
                             cpu_threshold, mem_threshold, disk_threshold)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (ip, port, username, encrypted_pwd, description,
              cpu_threshold or Config.DEFAULT_CPU_THRESHOLD,
              mem_threshold or Config.DEFAULT_MEM_THRESHOLD,
              disk_threshold or Config.DEFAULT_DISK_THRESHOLD))
        
        host_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return host_id
    
    def get_all_hosts(self):
        """获取所有主机"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM hosts ORDER BY created_at DESC')
        hosts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return hosts
    
    def get_host(self, host_id):
        """获取单个主机"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM hosts WHERE id = ?', (host_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def update_host_status(self, host_id, status):
        """更新主机状态"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 获取当前状态
        cursor.execute('SELECT status FROM hosts WHERE id = ?', (host_id,))
        row = cursor.fetchone()
        old_status = row[0] if row else None
        
        # 如果状态发生变化，记录变更
        if old_status != status:
            cursor.execute('''
                INSERT INTO host_status_changes (host_id, old_status, new_status)
                VALUES (?, ?, ?)
            ''', (host_id, old_status, status))
        
        # 更新状态
        cursor.execute('''
            UPDATE hosts SET status = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (status, host_id))
        conn.commit()
        conn.close()
    
    def delete_host(self, host_id):
        """删除主机"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM hosts WHERE id = ?', (host_id,))
        conn.commit()
        conn.close()
    
    def update_host(self, host_id, port=None, username=None, password=None, 
                    description=None, cpu_threshold=None, mem_threshold=None, 
                    disk_threshold=None):
        """更新主机信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 构建更新语句
        updates = []
        params = []
        
        if port is not None:
            updates.append('port = ?')
            params.append(port)
        if username is not None:
            updates.append('username = ?')
            params.append(username)
        if password is not None:
            encrypted_pwd = self.encrypt_password(password)
            updates.append('password = ?')
            params.append(encrypted_pwd)
        if description is not None:
            updates.append('description = ?')
            params.append(description)
        if cpu_threshold is not None:
            updates.append('cpu_threshold = ?')
            params.append(cpu_threshold)
        if mem_threshold is not None:
            updates.append('mem_threshold = ?')
            params.append(mem_threshold)
        if disk_threshold is not None:
            updates.append('disk_threshold = ?')
            params.append(disk_threshold)
        
        if updates:
            updates.append('updated_at = CURRENT_TIMESTAMP')
            sql = f"UPDATE hosts SET {', '.join(updates)} WHERE id = ?"
            params.append(host_id)
            cursor.execute(sql, params)
            conn.commit()
        
        conn.close()
    
    # 监控数据管理
    def add_metric(self, host_id, cpu_usage, mem_total, mem_used, mem_usage,
                   disk_total, disk_used, disk_usage, load_avg, uptime,
                   net_bytes_recv=0, net_bytes_sent=0, net_speed_down=0, net_speed_up=0):
        """添加监控数据"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO metrics (host_id, cpu_usage, mem_total, mem_used, mem_usage,
                               disk_total, disk_used, disk_usage, load_avg, uptime,
                               net_bytes_recv, net_bytes_sent, net_speed_down, net_speed_up)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (host_id, cpu_usage, mem_total, mem_used, mem_usage,
              disk_total, disk_used, disk_usage, load_avg, uptime,
              net_bytes_recv, net_bytes_sent, net_speed_down, net_speed_up))
        conn.commit()
        conn.close()
    
    def get_latest_metrics(self, host_id):
        """获取最新监控数据"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM metrics WHERE host_id = ? 
            ORDER BY id DESC LIMIT 1
        ''', (host_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_metrics_history(self, host_id, hours=1):
        """获取历史监控数据"""
        conn = self.get_connection()
        cursor = conn.cursor()
        # 使用SQLite的datetime函数
        cursor.execute('''
            SELECT * FROM metrics 
            WHERE host_id = ? 
            AND timestamp >= datetime('now', '-' || ? || ' hours')
            ORDER BY timestamp ASC
        ''', (host_id, hours))
        metrics = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return metrics
    
    def get_metrics_by_time_range(self, host_id, start_time, end_time):
        """按自定义时间范围获取监控数据"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM metrics 
            WHERE host_id = ? 
            AND timestamp >= ? 
            AND timestamp <= ?
            ORDER BY timestamp ASC
        ''', (host_id, start_time, end_time))
        metrics = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return metrics
    
    def get_metrics_date_range(self, host_id):
        """获取主机数据的日期范围（最早和最晚的数据时间）"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT MIN(timestamp) as min_time, MAX(timestamp) as max_time
            FROM metrics 
            WHERE host_id = ?
        ''', (host_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row and row['min_time'] and row['max_time']:
            return {
                'min_time': row['min_time'],
                'max_time': row['max_time']
            }
        return None
    
    # 告警管理
    def add_alert(self, host_id, alert_type, threshold, current_value):
        """添加告警"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO alerts (host_id, alert_type, threshold, current_value)
            VALUES (?, ?, ?, ?)
        ''', (host_id, alert_type, threshold, current_value))
        conn.commit()
        conn.close()
    
    def get_active_alerts(self):
        """获取活跃告警"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.*, h.ip, h.description 
            FROM alerts a
            JOIN hosts h ON a.host_id = h.id
            WHERE a.status = 'active'
            ORDER BY a.created_at DESC
        ''')
        alerts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return alerts
    
    def get_recent_status_changes(self, limit=10):
        """获取最近的主机状态变更"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if limit is None:
            # 不限制条数，返回全部
            cursor.execute('''
                SELECT sc.*, h.ip, h.description
                FROM host_status_changes sc
                JOIN hosts h ON sc.host_id = h.id
                ORDER BY sc.changed_at DESC
            ''')
        else:
            # 限制条数
            cursor.execute('''
                SELECT sc.*, h.ip, h.description
                FROM host_status_changes sc
                JOIN hosts h ON sc.host_id = h.id
                ORDER BY sc.changed_at DESC
                LIMIT ?
            ''', (limit,))
        
        changes = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return changes
    
    def cleanup_old_data(self):
        """清理过期数据"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 获取保留天数设置
        cursor.execute("SELECT value FROM settings WHERE key = 'data_retention_days'")
        row = cursor.fetchone()
        retention_days = int(row[0]) if row else Config.DEFAULT_DATA_RETENTION
        
        if retention_days > 0:  # -1 表示不限制
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            cursor.execute('DELETE FROM metrics WHERE timestamp < ?', (cutoff_date,))
            cursor.execute('''
                DELETE FROM alerts 
                WHERE status = 'resolved' AND resolved_at < ?
            ''', (cutoff_date,))
            conn.commit()
        
        conn.close()
