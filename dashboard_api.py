"""
监控大屏API模块
提供大屏所需的数据聚合接口
"""
from flask import Blueprint, jsonify, request
from database import Database

# 创建蓝图
dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

# 初始化数据库
db = Database()


@dashboard_bp.route('/overview', methods=['GET'])
def get_overview():
    """获取大屏概览数据"""
    try:
        # 获取所有主机
        hosts = db.get_all_hosts()
        
        # 统计在线主机数
        online_count = sum(1 for h in hosts if h['status'] == 'online')
        total_count = len(hosts)
        
        # 计算平均CPU、内存、磁盘使用率（只统计在线主机）
        online_hosts = [h for h in hosts if h['status'] == 'online']
        
        avg_cpu = 0
        avg_mem = 0
        avg_disk = 0
        
        if online_hosts:
            cpu_sum = 0
            mem_sum = 0
            disk_sum = 0
            valid_count = 0
            
            for host in online_hosts:
                metric = db.get_latest_metrics(host['id'])
                if metric:
                    cpu_sum += metric.get('cpu_usage', 0)
                    mem_sum += metric.get('mem_usage', 0)
                    disk_sum += metric.get('disk_usage', 0)
                    valid_count += 1
            
            if valid_count > 0:
                avg_cpu = round(cpu_sum / valid_count, 1)
                avg_mem = round(mem_sum / valid_count, 1)
                avg_disk = round(disk_sum / valid_count, 1)
        
        # 获取活跃告警数
        alerts = db.get_active_alerts()
        alert_count = len(alerts)
        
        return jsonify({
            'success': True,
            'data': {
                'online_hosts': online_count,
                'total_hosts': total_count,
                'avg_cpu': avg_cpu,
                'avg_mem': avg_mem,
                'avg_disk': avg_disk,
                'active_alerts': alert_count
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@dashboard_bp.route('/hosts', methods=['GET'])
def get_hosts_metrics():
    """获取所有主机的当前指标（用于仪表盘）"""
    try:
        hosts = db.get_all_hosts()
        
        hosts_data = []
        for host in hosts:
            metric = db.get_latest_metrics(host['id'])
            
            host_info = {
                'id': host['id'],
                'ip': host['ip'],
                'description': host['description'],
                'status': host['status'],
                'cpu_usage': 0,
                'mem_usage': 0,
                'disk_usage': 0,
                'net_speed_down': 0,
                'net_speed_up': 0
            }
            
            if metric:
                host_info.update({
                    'cpu_usage': round(metric.get('cpu_usage', 0), 1),
                    'mem_usage': round(metric.get('mem_usage', 0), 1),
                    'disk_usage': round(metric.get('disk_usage', 0), 1),
                    'net_speed_down': round(metric.get('net_speed_down', 0), 2),
                    'net_speed_up': round(metric.get('net_speed_up', 0), 2)
                })
            
            hosts_data.append(host_info)
        
        # 按IP地址升序排列
        hosts_data.sort(key=lambda x: tuple(map(int, x['ip'].split('.'))))
        
        return jsonify({
            'success': True,
            'data': hosts_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@dashboard_bp.route('/history/<int:host_id>', methods=['GET'])
def get_host_history(host_id):
    """获取指定主机的历史数据（用于趋势图）"""
    try:
        # 获取时间范围参数（小时）
        hours = request.args.get('hours', default=1, type=int)
        
        # 获取历史数据
        metrics = db.get_metrics_history(host_id, hours=hours)
        
        # 格式化数据
        history_data = []
        for metric in metrics:
            history_data.append({
                'timestamp': metric['timestamp'],
                'cpu_usage': round(metric.get('cpu_usage', 0), 1),
                'mem_usage': round(metric.get('mem_usage', 0), 1),
                'disk_usage': round(metric.get('disk_usage', 0), 1),
                'net_speed_down': round(metric.get('net_speed_down', 0), 2),
                'net_speed_up': round(metric.get('net_speed_up', 0), 2)
            })
        
        return jsonify({
            'success': True,
            'data': history_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@dashboard_bp.route('/trend', methods=['GET'])
def get_multi_host_trend():
    """获取多主机趋势对比数据"""
    try:
        # 获取时间范围参数
        hours = request.args.get('hours', default=1, type=int)
        
        # 获取所有在线主机
        hosts = db.get_all_hosts()
        online_hosts = [h for h in hosts if h['status'] == 'online']
        
        # 构建多主机数据
        trend_data = {
            'timestamps': [],
            'hosts': []
        }
        
        # 获取每个主机的历史数据
        for host in online_hosts[:5]:  # 最多显示5个主机
            metrics = db.get_metrics_history(host['id'], hours=hours)
            
            host_data = {
                'id': host['id'],
                'ip': host['ip'],
                'description': host['description'],
                'cpu': [],
                'mem': [],
                'disk': []
            }
            
            timestamps = []
            for metric in metrics:
                timestamps.append(metric['timestamp'])
                host_data['cpu'].append(round(metric.get('cpu_usage', 0), 1))
                host_data['mem'].append(round(metric.get('mem_usage', 0), 1))
                host_data['disk'].append(round(metric.get('disk_usage', 0), 1))
            
            # 使用第一个主机的时间戳作为基准
            if not trend_data['timestamps']:
                trend_data['timestamps'] = timestamps
            
            trend_data['hosts'].append(host_data)
        
        return jsonify({
            'success': True,
            'data': trend_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
