#!/usr/bin/env python3
"""
Mini Agent - 轻量级监控代理
功能：实时监控网络速度、CPU、内存、磁盘等指标
部署：复制到目标机器，通过systemd管理
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import time
import os


class SystemMonitor:
    def __init__(self):
        self.last_net_time = time.time()
        self.last_bytes_recv = 0
        self.last_bytes_sent = 0
        self.interface_name = None  # 主网卡名称
        
    def get_primary_interface(self):
        """获取主网卡名称"""
        if self.interface_name:
            return self.interface_name
            
        try:
            with open('/proc/net/dev', 'r') as f:
                lines = f.readlines()[2:]  # 跳过前两行标题
                
            max_bytes = 0
            primary_iface = None
            
            for line in lines:
                if ':' in line:
                    iface, stats = line.split(':', 1)
                    iface = iface.strip()
                    
                    # 排除回环接口
                    if iface == 'lo':
                        continue
                    
                    # 只考虑常见网卡
                    if not any(iface.startswith(prefix) for prefix in ['eth', 'ens', 'eno', 'enp']):
                        continue
                    
                    parts = stats.split()
                    bytes_recv = int(parts[0])
                    bytes_sent = int(parts[8])
                    total_bytes = bytes_recv + bytes_sent
                    
                    if total_bytes > max_bytes:
                        max_bytes = total_bytes
                        primary_iface = iface
            
            self.interface_name = primary_iface or 'eth0'
            return self.interface_name
        except:
            return 'eth0'
    
    def get_network_speed(self):
        """获取实时网速（MB/s）"""
        try:
            iface = self.get_primary_interface()
            
            with open('/proc/net/dev', 'r') as f:
                for line in f:
                    if iface in line and ':' in line:
                        parts = line.split(':')[1].split()
                        bytes_recv = int(parts[0])
                        bytes_sent = int(parts[8])
                        break
                else:
                    return {'download': 0, 'upload': 0, 'total_recv': 0, 'total_sent': 0}
            
            current_time = time.time()
            time_diff = current_time - self.last_net_time
            
            # 计算速度
            if self.last_net_time > 0 and time_diff > 0:
                speed_down = (bytes_recv - self.last_bytes_recv) / time_diff / (1024 * 1024)
                speed_up = (bytes_sent - self.last_bytes_sent) / time_diff / (1024 * 1024)
            else:
                speed_down = 0
                speed_up = 0
            
            # 更新状态
            self.last_bytes_recv = bytes_recv
            self.last_bytes_sent = bytes_sent
            self.last_net_time = current_time
            
            return {
                'download': round(speed_down, 2),
                'upload': round(speed_up, 2),
                'total_recv': bytes_recv,
                'total_sent': bytes_sent
            }
        except Exception as e:
            return {'download': 0, 'upload': 0, 'total_recv': 0, 'total_sent': 0, 'error': str(e)}
    
    def get_cpu_usage(self):
        """获取CPU使用率"""
        try:
            with open('/proc/stat', 'r') as f:
                line = f.readline()
            
            parts = line.split()
            user = int(parts[1])
            nice = int(parts[2])
            system = int(parts[3])
            idle = int(parts[4])
            
            total = user + nice + system + idle
            usage = ((total - idle) / total) * 100 if total > 0 else 0
            
            return round(usage, 2)
        except:
            return 0
    
    def get_memory_info(self):
        """获取内存信息"""
        try:
            with open('/proc/meminfo', 'r') as f:
                lines = f.readlines()
            
            mem_info = {}
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    mem_info[key.strip()] = int(value.strip().split()[0])
            
            total = mem_info.get('MemTotal', 0) // 1024  # 转换为MB
            available = mem_info.get('MemAvailable', mem_info.get('MemFree', 0)) // 1024
            used = total - available
            usage = (used / total * 100) if total > 0 else 0
            
            return {
                'total': total,
                'used': used,
                'usage': round(usage, 2)
            }
        except:
            return {'total': 0, 'used': 0, 'usage': 0}
    
    def get_disk_usage(self):
        """获取磁盘使用率"""
        try:
            st = os.statvfs('/')
            total = (st.f_blocks * st.f_frsize) // (1024 * 1024)  # MB
            available = (st.f_bavail * st.f_frsize) // (1024 * 1024)
            used = total - available
            usage = (used / total * 100) if total > 0 else 0
            
            return {
                'total': total,
                'used': used,
                'usage': round(usage, 2)
            }
        except:
            return {'total': 0, 'used': 0, 'usage': 0}
    
    def get_load_average(self):
        """获取系统负载"""
        try:
            with open('/proc/loadavg', 'r') as f:
                loadavg = f.read().strip().split()[:3]
            return ', '.join(loadavg)
        except:
            return '0, 0, 0'
    
    def get_all_metrics(self):
        """获取所有监控指标"""
        return {
            'network': self.get_network_speed(),
            'cpu': {'usage': self.get_cpu_usage()},
            'memory': self.get_memory_info(),
            'disk': self.get_disk_usage(),
            'load_avg': self.get_load_average(),
            'timestamp': int(time.time())
        }


# 全局监控器实例
monitor = SystemMonitor()


class AgentHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        """禁用访问日志"""
        pass
    
    def do_GET(self):
        """处理HTTP GET请求"""
        try:
            if self.path == '/metrics':
                # 返回所有指标
                data = monitor.get_all_metrics()
            elif self.path == '/network':
                # 只返回网络速度
                data = monitor.get_network_speed()
            elif self.path == '/health':
                # 健康检查
                data = {'status': 'ok', 'timestamp': int(time.time())}
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'{"error": "Not Found"}')
                return
            
            # 返回JSON响应
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode('utf-8'))
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            error_data = {'error': str(e)}
            self.wfile.write(json.dumps(error_data).encode('utf-8'))


def main():
    """启动Agent服务"""
    port = 9100
    server_address = ('0.0.0.0', port)
    
    print(f"Mini Agent starting on port {port}...")
    print(f"Endpoints:")
    print(f"  - http://0.0.0.0:{port}/metrics   (所有指标)")
    print(f"  - http://0.0.0.0:{port}/network   (网络速度)")
    print(f"  - http://0.0.0.0:{port}/health    (健康检查)")
    
    httpd = HTTPServer(server_address, AgentHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        httpd.shutdown()


if __name__ == '__main__':
    main()
