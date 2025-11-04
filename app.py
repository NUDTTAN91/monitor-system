from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from database import Database
from collector import MetricsCollector
from scheduler import TaskScheduler
from config import Config
import atexit
from dashboard_api import dashboard_bp  # 导入大屏API蓝图

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

# 注册蓝图
app.register_blueprint(dashboard_bp)

# 初始化组件
db = Database()
collector = MetricsCollector()
scheduler = TaskScheduler()

# 启动定时任务
scheduler.start()

# 确保应用退出时停止定时任务
atexit.register(lambda: scheduler.stop())


# ==================== 页面路由 ====================

@app.route('/')
def index():
    """主机管理页面"""
    # 直接返回静态HTML文件，避免Jinja2渲染问题
    template_path = os.path.join(app.root_path, 'templates', 'index.html')
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    from flask import Response
    return Response(content, mimetype='text/html')

@app.route('/dashboard')
def dashboard():
    """监控大屏页面"""
    # 直接返回静态HTML文件，避免Jinja2渲染问题
    template_path = os.path.join(app.root_path, 'templates', 'dashboard.html')
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    from flask import Response
    return Response(content, mimetype='text/html')


# ==================== API路由 - 主机管理 ====================

@app.route('/api/hosts', methods=['GET'])
def get_hosts():
    """获取所有主机列表"""
    try:
        hosts = db.get_all_hosts()
        # 获取每个主机的最新监控数据
        for host in hosts:
            latest_metric = db.get_latest_metrics(host['id'])
            if latest_metric:
                host['latest_metric'] = latest_metric
            else:
                host['latest_metric'] = None
        
        return jsonify({
            'success': True,
            'data': hosts
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/hosts', methods=['POST'])
def add_host():
    """添加主机并自动部署Agent"""
    try:
        data = request.get_json()
        
        # 验证必填字段
        if not all(k in data for k in ['ip', 'username', 'password']):
            return jsonify({
                'success': False,
                'message': '缺少必填字段'
            }), 400
        
        # 添加主机（状态设为'initializing'）
        host_id = db.add_host(
            ip=data['ip'],
            username=data['username'],
            password=data['password'],
            port=data.get('port', 22),
            description=data.get('description', ''),
            cpu_threshold=data.get('cpu_threshold'),
            mem_threshold=data.get('mem_threshold'),
            disk_threshold=data.get('disk_threshold')
        )
        
        # 设置主机状态为'初始化中'
        db.update_host_status(host_id, 'initializing')
        
        # 获取主机信息
        host = db.get_host(host_id)
        
        # 在后台线程部署Agent（异步）
        import threading
        def deploy_and_collect():
            # 1. 部署Agent
            deploy_success = collector.deploy_agent(host)
            
            # 2. 采集一次数据
            collector.collect_from_host(host)
        
        # 启动后台线程
        thread = threading.Thread(target=deploy_and_collect)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'message': '主机添加成功，正在初始化...',
            'data': {'host_id': host_id, 'status': 'initializing'}
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/hosts/<int:host_id>', methods=['DELETE'])
def delete_host(host_id):
    """删除主机"""
    try:
        db.delete_host(host_id)
        return jsonify({
            'success': True,
            'message': '主机删除成功'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/hosts/<int:host_id>', methods=['PUT'])
def update_host(host_id):
    """更新主机信息"""
    try:
        data = request.get_json()
        
        # 更新主机信息
        db.update_host(
            host_id=host_id,
            port=data.get('port'),
            username=data.get('username'),
            password=data.get('password'),  # 如果为None则不更新
            description=data.get('description'),
            cpu_threshold=data.get('cpu_threshold'),
            mem_threshold=data.get('mem_threshold'),
            disk_threshold=data.get('disk_threshold')
        )
        
        return jsonify({
            'success': True,
            'message': '主机更新成功'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/hosts/<int:host_id>', methods=['GET'])
def get_host(host_id):
    """获取单个主机详情"""
    try:
        host = db.get_host(host_id)
        if not host:
            return jsonify({
                'success': False,
                'message': '主机不存在'
            }), 404
        
        # 获取最新监控数据
        latest_metric = db.get_latest_metrics(host_id)
        host['latest_metric'] = latest_metric
        
        return jsonify({
            'success': True,
            'data': host
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ==================== API路由 - 监控数据 ====================

@app.route('/api/metrics/latest', methods=['GET'])
def get_all_latest_metrics():
    """获取所有主机的最新监控数据"""
    try:
        hosts = db.get_all_hosts()
        result = []
        
        for host in hosts:
            latest_metric = db.get_latest_metrics(host['id'])
            result.append({
                'host': host,
                'metric': latest_metric
            })
        
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/metrics/<int:host_id>/history', methods=['GET'])
def get_metrics_history(host_id):
    """获取主机历史监控数据"""
    try:
        # 支持两种方式：1. 按小时数  2. 自定义时间范围
        start_time = request.args.get('start')
        end_time = request.args.get('end')
        
        if start_time and end_time:
            # 自定义时间范围
            metrics = db.get_metrics_by_time_range(host_id, start_time, end_time)
        else:
            # 按小时数
            hours = request.args.get('hours', default=1, type=int)
            metrics = db.get_metrics_history(host_id, hours)
        
        return jsonify({
            'success': True,
            'data': metrics
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/metrics/<int:host_id>/date-range', methods=['GET'])
def get_metrics_date_range(host_id):
    """获取主机数据的日期范围"""
    try:
        date_range = db.get_metrics_date_range(host_id)
        return jsonify({
            'success': True,
            'data': date_range
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/metrics/collect', methods=['POST'])
def trigger_collect():
    """手动触发数据采集"""
    try:
        results = collector.collect_all()
        return jsonify({
            'success': True,
            'message': '数据采集完成',
            'data': results
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ==================== API路由 - 告警管理 ====================

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """获取活跃告警"""
    try:
        alerts = db.get_active_alerts()
        return jsonify({
            'success': True,
            'data': alerts
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/status-changes', methods=['GET'])
def get_status_changes():
    """获取主机状态变更记录"""
    try:
        # 如果没有limit参数，返回全部；否则返回指定条数
        limit = request.args.get('limit', default=None, type=int)
        changes = db.get_recent_status_changes(limit)
        return jsonify({
            'success': True,
            'data': changes
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ==================== API路由 - 统计数据 ====================

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取统计数据"""
    try:
        hosts = db.get_all_hosts()
        online_count = sum(1 for h in hosts if h['status'] == 'online')
        
        # 计算平均CPU和内存使用率
        total_cpu = 0
        total_mem = 0
        metric_count = 0
        
        for host in hosts:
            metric = db.get_latest_metrics(host['id'])
            if metric:
                total_cpu += metric['cpu_usage'] or 0
                total_mem += metric['mem_usage'] or 0
                metric_count += 1
        
        avg_cpu = round(total_cpu / metric_count, 2) if metric_count > 0 else 0
        avg_mem = round(total_mem / metric_count, 2) if metric_count > 0 else 0
        
        # 活跃告警数
        alerts = db.get_active_alerts()
        alert_count = len(alerts)
        
        return jsonify({
            'success': True,
            'data': {
                'total_hosts': len(hosts),
                'online_hosts': online_count,
                'offline_hosts': len(hosts) - online_count,
                'avg_cpu': avg_cpu,
                'avg_mem': avg_mem,
                'active_alerts': alert_count
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ==================== 错误处理 ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'message': '页面不存在'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'message': '服务器内部错误'
    }), 500


# ==================== 启动应用 ====================

if __name__ == '__main__':
    print("=" * 50)
    print("服务器监控系统启动中...")
    print(f"访问地址: http://0.0.0.0:80")
    print("=" * 50)
    app.run(host='0.0.0.0', port=80, debug=False)
