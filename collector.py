import subprocess
import subprocess
import json
import re
import os
import requests
from datetime import datetime, timezone
from database import Database

class MetricsCollector:
    def __init__(self):
        self.db = Database()
        self.agent_port = 9100
        self.agent_timeout = 2  # Agent请求超时时间（秒）
    
    def collect_from_host(self, host):
        """从单个主机采集数据（优先使用Agent，失败则降级到Ansible）"""
        try:
            # 尝试从Agent获取数据
            agent_data = self._collect_from_agent(host)
            
            if agent_data:
                # Agent采集成功
                print(f"[Agent采集] {host['ip']} - 成功", flush=True)
                return self._save_agent_data(host, agent_data)
            else:
                # Agent失败，降级到Ansible
                print(f"[Agent采集] {host['ip']} - 失败，降级到Ansible", flush=True)
                return self._collect_from_ansible(host)
                
        except Exception as e:
            print(f"采集失败 {host['ip']}: {str(e)}", flush=True)
            self.db.update_host_status(host['id'], 'offline')
            return False
    
    def _collect_from_agent(self, host):
        """从Agent获取监控数据"""
        try:
            url = f"http://{host['ip']}:{self.agent_port}/metrics"
            response = requests.get(url, timeout=self.agent_timeout)
            
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except:
            return None
    
    def _save_agent_data(self, host, data):
        """保存Agent采集的数据"""
        try:
            # 解析Agent数据
            cpu_usage = data.get('cpu', {}).get('usage', 0)
            mem_info = data.get('memory', {})
            disk_info = data.get('disk', {})
            net_info = data.get('network', {})
            load_avg = data.get('load_avg', '0, 0, 0')
            
            # Uptime需要从Ansible获取（Agent暂不提供）
            try:
                password = self.db.decrypt_password(host['password'])
                uptime = self._get_uptime(host['ip'], host['username'], password, host['port'])
            except:
                uptime = 'unknown'
            
            # 保存到数据库
            self.db.add_metric(
                host_id=host['id'],
                cpu_usage=cpu_usage,
                mem_total=mem_info.get('total', 0),
                mem_used=mem_info.get('used', 0),
                mem_usage=mem_info.get('usage', 0),
                disk_total=disk_info.get('total', 0),
                disk_used=disk_info.get('used', 0),
                disk_usage=disk_info.get('usage', 0),
                load_avg=load_avg,
                uptime=uptime,
                net_bytes_recv=net_info.get('total_recv', 0),
                net_bytes_sent=net_info.get('total_sent', 0),
                net_speed_down=net_info.get('download', 0),
                net_speed_up=net_info.get('upload', 0)
            )
            
            # 更新主机状态
            self.db.update_host_status(host['id'], 'online')
            
            # 检查告警
            self._check_alerts(host, cpu_usage, mem_info.get('usage', 0), disk_info.get('usage', 0))
            
            return True
        except Exception as e:
            print(f"[Agent数据保存失败] {host['ip']}: {str(e)}", flush=True)
            return False
    
    def _collect_from_ansible(self, host):
        """使用Ansible采集数据（降级方案）"""
        try:
            # 解密密码
            password = self.db.decrypt_password(host['password'])
            
            # 采集CPU使用率
            cpu_usage = self._get_cpu_usage(host['ip'], host['username'], password, host['port'])
            
            # 采集内存信息
            mem_info = self._get_memory_info(host['ip'], host['username'], password, host['port'])
            
            # 采集磁盘信息
            disk_info = self._get_disk_info(host['ip'], host['username'], password, host['port'])
            
            # 采集系统负载
            load_avg = self._get_load_average(host['ip'], host['username'], password, host['port'])
            
            # 采集运行时间
            uptime = self._get_uptime(host['ip'], host['username'], password, host['port'])
            
            # 采集网络流量信息
            net_info = self._get_network_info(host['ip'], host['username'], password, host['port'], host['id'])
            
            # 保存到数据库
            self.db.add_metric(
                host_id=host['id'],
                cpu_usage=cpu_usage,
                mem_total=mem_info['total'],
                mem_used=mem_info['used'],
                mem_usage=mem_info['usage'],
                disk_total=disk_info['total'],
                disk_used=disk_info['used'],
                disk_usage=disk_info['usage'],
                load_avg=load_avg,
                uptime=uptime,
                net_bytes_recv=net_info['bytes_recv'],
                net_bytes_sent=net_info['bytes_sent'],
                net_speed_down=net_info['speed_down'],
                net_speed_up=net_info['speed_up']
            )
            
            # 更新主机状态
            self.db.update_host_status(host['id'], 'online')
            
            # 检查告警
            self._check_alerts(host, cpu_usage, mem_info['usage'], disk_info['usage'])
            
            return True
            
        except Exception as e:
            print(f"[Ansible采集失败] {host['ip']}: {str(e)}", flush=True)
            self.db.update_host_status(host['id'], 'offline')
            return False
    
    def deploy_agent(self, host):
        """自动部署Agent到目标主机"""
        try:
            password = self.db.decrypt_password(host['password'])
            ip = host['ip']
            username = host['username']
            port = host['port']
            
            print(f"[Agent部署] {ip} - 开始部署...", flush=True)
            
            # 1. 检查主机连通性
            ping_result = subprocess.run(['ping', '-c', '1', '-W', '2', ip], 
                                        capture_output=True, timeout=5)
            if ping_result.returncode != 0:
                print(f"[Agent部署] {ip} - 主机不可达", flush=True)
                return False
            
            # 2. 复制Agent脚本
            self._ansible_copy_file(ip, username, password, port, 
                                   'network_agent.py', 
                                   '/usr/local/bin/network_agent.py', 
                                   '0755')
            print(f"[Agent部署] {ip} - Agent脚本已复制", flush=True)
            
            # 3. 复制systemd服务文件
            self._ansible_copy_file(ip, username, password, port,
                                   'network-agent.service',
                                   '/etc/systemd/system/network-agent.service',
                                   '0644')
            print(f"[Agent部署] {ip} - systemd服务已配置", flush=True)
            
            # 4. 启动Agent服务
            self._ansible_shell(ip, username, password, port, 'systemctl daemon-reload')
            self._ansible_shell(ip, username, password, port, 'systemctl enable network-agent')
            self._ansible_shell(ip, username, password, port, 'systemctl restart network-agent')
            print(f"[Agent部署] {ip} - Agent服务已启动", flush=True)
            
            # 5. 等待Agent启动
            import time
            time.sleep(3)
            
            # 6. 验证Agent是否运行
            try:
                url = f"http://{ip}:{self.agent_port}/health"
                response = requests.get(url, timeout=2)
                if response.status_code == 200:
                    print(f"[Agent部署] {ip} - 部署成功！", flush=True)
                    return True
                else:
                    print(f"[Agent部署] {ip} - 健康检查失败 (HTTP {response.status_code})", flush=True)
                    return False
            except:
                print(f"[Agent部署] {ip} - 健康检查失败", flush=True)
                return False
                
        except Exception as e:
            print(f"[Agent部署] {ip} - 部署失败: {str(e)}", flush=True)
            return False
    
    def _ansible_copy_file(self, ip, username, password, port, src, dest, mode):
        """使用Ansible复制文件"""
        env = os.environ.copy()
        env['ANSIBLE_HOST_KEY_CHECKING'] = 'False'
        env['ANSIBLE_DEPRECATION_WARNINGS'] = 'False'
        env['ANSIBLE_COMMAND_WARNINGS'] = 'False'
        
        cmd = [
            'ansible', ip, '-i', f'{ip},', '-m', 'copy',
            '-a', f'src={src} dest={dest} mode={mode}',
            '-u', username,
            '--extra-vars', f'ansible_password={password} ansible_port={port}'
        ]
        
        result = subprocess.run(cmd, capture_output=True, env=env, timeout=30)
        if result.returncode != 0:
            raise Exception(f"文件复制失败: {result.stderr.decode()}")
    
    def _ansible_shell(self, ip, username, password, port, command):
        """使用Ansible执行Shell命令"""
        env = os.environ.copy()
        env['ANSIBLE_HOST_KEY_CHECKING'] = 'False'
        env['ANSIBLE_DEPRECATION_WARNINGS'] = 'False'
        env['ANSIBLE_COMMAND_WARNINGS'] = 'False'
        
        cmd = [
            'ansible', ip, '-i', f'{ip},', '-m', 'shell',
            '-a', command,
            '-u', username,
            '--extra-vars', f'ansible_password={password} ansible_port={port}'
        ]
        
        result = subprocess.run(cmd, capture_output=True, env=env, timeout=30)
        if result.returncode != 0:
            raise Exception(f"命令执行失败: {result.stderr.decode()}")
        """仅获取uptime（轻量级Ansible调用）"""
        try:
            password = self.db.decrypt_password(host['password'])
            return self._get_uptime(host['ip'], host['username'], password, host['port'])
        except:
            return 'unknown'
    
    def _run_ansible_command(self, ip, username, password, port, command):
        """执行Ansible命令"""
        ansible_cmd = [
            'ansible',
            ip,
            '-i', f'{ip},',
            '-m', 'shell',
            '-a', command,
            '-u', username,
            '--extra-vars', f'ansible_password={password} ansible_port={port}'
        ]
        
        # 设置环境变量禁用警告和主机密钥检查
        env = os.environ.copy()
        env['ANSIBLE_DEPRECATION_WARNINGS'] = 'False'
        env['ANSIBLE_COMMAND_WARNINGS'] = 'False'
        env['ANSIBLE_LOCALHOST_WARNING'] = 'False'
        env['ANSIBLE_INVENTORY_UNPARSED_WARNING'] = 'False'
        env['ANSIBLE_HOST_KEY_CHECKING'] = 'False'  # 禁用主机密钥检查
        
        try:
            result = subprocess.run(
                ansible_cmd,
                capture_output=True,
                text=True,
                timeout=10,
                env=env
            )
            
            if result.returncode == 0:
                # 解析输出
                output = result.stdout.strip()
                # Ansible输出格式: IP | SUCCESS | rc=0 >> 实际输出
                # 或者多行格式
                lines = output.split('\n')
                
                # 找到实际输出
                for i, line in enumerate(lines):
                    if 'SUCCESS' in line and 'rc=0' in line:
                        # 如果是同一行，查找 >> 后的内容
                        if '>>' in line:
                            return line.split('>>', 1)[1].strip()
                        # 如果是多行，返回下一行
                        elif i + 1 < len(lines):
                            return lines[i + 1].strip()
                
                # 如果没有找到标准格式，返回最后一行
                return lines[-1].strip() if lines else ''
            else:
                error_msg = result.stderr.strip()
                # 过滤掉警告信息，只保留真正的错误
                error_lines = [line for line in error_msg.split('\n') 
                              if not line.startswith('[WARNING]') 
                              and not line.startswith('[DEPRECATION WARNING]')
                              and line.strip()]
                raise Exception(f"Ansible执行失败: {' '.join(error_lines) if error_lines else 'Unknown error'}")
                
        except subprocess.TimeoutExpired:
            raise Exception("命令执行超时")
        except Exception as e:
            raise Exception(f"执行错误: {str(e)}")
    
    def _get_cpu_usage(self, ip, username, password, port):
        """获取CPU使用率"""
        cmd = "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
        output = self._run_ansible_command(ip, username, password, port, cmd)
        try:
            return float(output)
        except:
            # 备用方案
            cmd = "grep 'cpu ' /proc/stat | awk '{usage=($2+$4)*100/($2+$4+$5)} END {print usage}'"
            output = self._run_ansible_command(ip, username, password, port, cmd)
            return round(float(output), 2)
    
    def _get_memory_info(self, ip, username, password, port):
        """获取内存信息"""
        cmd = "free -m | grep Mem | awk '{print $2,$3}'"
        output = self._run_ansible_command(ip, username, password, port, cmd)
        
        parts = output.split()
        total = int(parts[0])
        used = int(parts[1])
        usage = round((used / total) * 100, 2)
        
        return {
            'total': total,
            'used': used,
            'usage': usage
        }
    
    def _get_disk_info(self, ip, username, password, port):
        """获取磁盘信息"""
        cmd = "df -m / | tail -1 | awk '{print $2,$3,$5}'"
        output = self._run_ansible_command(ip, username, password, port, cmd)
        
        parts = output.split()
        total = int(parts[0])
        used = int(parts[1])
        usage_str = parts[2].replace('%', '')
        usage = float(usage_str)
        
        return {
            'total': total,
            'used': used,
            'usage': usage
        }
    
    def _get_load_average(self, ip, username, password, port):
        """获取系统负载"""
        cmd = "uptime | awk -F'load average:' '{print $2}' | xargs"
        output = self._run_ansible_command(ip, username, password, port, cmd)
        return output.strip()
    
    def _get_uptime(self, ip, username, password, port):
        """获取运行时间"""
        cmd = "uptime -p"
        try:
            output = self._run_ansible_command(ip, username, password, port, cmd)
            return output.strip()
        except:
            # 备用方案
            cmd = "uptime | awk '{print $3,$4}' | sed 's/,//'"
            output = self._run_ansible_command(ip, username, password, port, cmd)
            return output.strip()
    
    def _get_network_info(self, ip, username, password, port, host_id):
        """获取网络流量信息并计算速度"""
        # 1. 读取/proc/net/dev获取网卡流量
        # 排除lo回环，选择流量最大的网卡（通常是主网卡）
        cmd = """cat /proc/net/dev | grep -E 'eth|ens|eno|enp' | awk '{print $1,$2,$10}' | sed 's/://'"""
        output = self._run_ansible_command(ip, username, password, port, cmd)
        
        # 解析输出，找到流量最大的网卡
        lines = output.strip().split('\n')
        max_bytes_recv = 0
        max_bytes_sent = 0
        
        for line in lines:
            if line.strip():
                parts = line.split()
                if len(parts) >= 3:
                    bytes_recv = int(parts[1])
                    bytes_sent = int(parts[2])
                    # 选择流量总和最大的网卡
                    if (bytes_recv + bytes_sent) > (max_bytes_recv + max_bytes_sent):
                        max_bytes_recv = bytes_recv
                        max_bytes_sent = bytes_sent
        
        # 2. 查询上一次的记录
        last_metric = self.db.get_latest_metrics(host_id)
        
        if last_metric:
            print(f"[网速-上次数据] {ip} - ID:{last_metric.get('id')}, 时间:{last_metric.get('timestamp')}, 接收:{last_metric.get('net_bytes_recv')}", flush=True)
        
        # 3. 计算速度
        speed_down = 0  # MB/s
        speed_up = 0    # MB/s
        
        # 只要有上一次记录就尝试计算，不管值是否为0
        if last_metric and 'net_bytes_recv' in last_metric and 'timestamp' in last_metric:
            try:
                # 获取上次的数据
                last_bytes_recv = last_metric['net_bytes_recv'] or 0
                last_bytes_sent = last_metric['net_bytes_sent'] or 0
                last_timestamp = datetime.strptime(last_metric['timestamp'], '%Y-%m-%d %H:%M:%S')
                current_timestamp = datetime.utcnow()  # 使用UTC时间匹配SQLite的CURRENT_TIMESTAMP
                
                # 计算时间差（秒）
                time_diff = (current_timestamp - last_timestamp).total_seconds()
                
                print(f"[网速计算] {ip} - 时间差: {time_diff}s, 上次: {last_bytes_recv}/{last_bytes_sent}, 当前: {max_bytes_recv}/{max_bytes_sent}", flush=True)
                
                # 检查是否服务器重启（累计值变小）
                if max_bytes_recv >= last_bytes_recv and max_bytes_sent >= last_bytes_sent and time_diff > 0:
                    # 计算速度：MB/s
                    bytes_recv_diff = max_bytes_recv - last_bytes_recv
                    bytes_sent_diff = max_bytes_sent - last_bytes_sent
                    
                    speed_down = round(bytes_recv_diff / time_diff / (1024 * 1024), 2)
                    speed_up = round(bytes_sent_diff / time_diff / (1024 * 1024), 2)
                    
                    print(f"[网速计算] {ip} - 下载: {speed_down} MB/s, 上传: {speed_up} MB/s", flush=True)
            except Exception as e:
                print(f"[网速计算失败] {ip} - {str(e)}", flush=True)
        
        return {
            'bytes_recv': max_bytes_recv,
            'bytes_sent': max_bytes_sent,
            'speed_down': speed_down,
            'speed_up': speed_up
        }
    
    def _check_alerts(self, host, cpu_usage, mem_usage, disk_usage):
        """检查告警条件"""
        # CPU告警
        if cpu_usage > host['cpu_threshold']:
            self.db.add_alert(
                host['id'], 
                'cpu', 
                host['cpu_threshold'], 
                cpu_usage
            )
        
        # 内存告警
        if mem_usage > host['mem_threshold']:
            self.db.add_alert(
                host['id'], 
                'memory', 
                host['mem_threshold'], 
                mem_usage
            )
        
        # 磁盘告警
        if disk_usage > host['disk_threshold']:
            self.db.add_alert(
                host['id'], 
                'disk', 
                host['disk_threshold'], 
                disk_usage
            )
    
    def collect_all(self):
        """采集所有主机数据（并行采集）"""
        import concurrent.futures
        import threading
        
        hosts = self.db.get_all_hosts()
        results = []
        
        # 使用线程池并行采集（最多5个并发）
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            # 提交所有采集任务
            future_to_host = {executor.submit(self.collect_from_host, host): host for host in hosts}
            
            # 获取结果
            for future in concurrent.futures.as_completed(future_to_host):
                host = future_to_host[future]
                try:
                    success = future.result()
                    results.append({
                        'host_id': host['id'],
                        'ip': host['ip'],
                        'success': success
                    })
                except Exception as e:
                    print(f"采集异常 {host['ip']}: {str(e)}", flush=True)
                    results.append({
                        'host_id': host['id'],
                        'ip': host['ip'],
                        'success': False
                    })
        
        return results
