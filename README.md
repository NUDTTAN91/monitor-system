# 服务器实时监控系统

<div align="center">

**一个功能强大的多服务器实时监控与管理系统**

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.3.3-green.svg)](https://flask.palletsprojects.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-brightgreen.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 📑 目录

- [系统简介](#系统简介)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [详细安装](#详细安装)
- [功能说明](#功能说明)
- [API文档](#api文档)
- [配置说明](#配置说明)
- [数据库结构](#数据库结构)
- [常见问题](#常见问题)
- [更新日志](#更新日志)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

---

## 系统简介

这是一个基于 **Python + Flask** 开发的分布式服务器监控系统，支持对多台 Linux 服务器进行实时监控和管理。系统采用 **容器化部署**，通过自动部署轻量级 Agent 实现高频数据采集，结合现代化的 Web 界面，提供直观的监控大屏和详细的数据分析功能。

### 适用场景

- 🖥️ **多服务器集中监控** - 统一管理分布在不同网络环境的多台服务器
- 📊 **实时数据大屏** - 16:9全屏大屏展示，适合会议室、NOC中心投屏
- ⚠️ **智能告警通知** - 基于阈值的自动告警，支持CPU、内存、磁盘监控
- 📈 **历史趋势分析** - 支持7天到永久的历史数据保留和趋势图表分析
- 🚀 **零侵入部署** - 被监控机器无需手动安装任何组件，自动化部署Agent

---

## 核心特性

### 🎯 主要功能

#### 1. **实时监控指标**
- ✅ **CPU使用率** - 精确到0.1%，实时更新
- ✅ **内存使用率** - 总量/已用/使用率三维度监控
- ✅ **磁盘使用率** - 根分区空间占用监控
- ✅ **网络速度** - 实时上传/下载速度（MB/s）
- ✅ **系统负载** - 1分钟、5分钟、15分钟平均负载
- ✅ **运行时间** - 系统启动时长追踪

#### 2. **监控大屏**
- 📺 **1920x1080固定比例设计** - 自动缩放适配各种屏幕
- 🔄 **0.5秒实时刷新** - 真正的实时数据更新
- 📊 **多维度可视化**
  - 顶部概览卡片（在线主机数、平均资源使用率、总网速、告警数量）
  - 左侧主机列表（IP地址升序排列，实时状态展示）
  - 中间仪表盘（选中主机的CPU/内存/磁盘仪表盘）
  - 趋势图表（1小时历史数据曲线）
  - 网络流量图（实时网速波动图）
  - 告警信息流（活跃告警+主机状态变更，时间倒序）

#### 3. **主机管理**
- ➕ **一键添加主机** - 输入IP、用户名、密码即可
- 🤖 **自动部署Agent** - 无需手动操作，系统自动通过SSH部署
- ⚙️ **灵活阈值配置** - 支持全局默认阈值和单机自定义阈值
- 📝 **主机备注** - 为每台主机添加描述信息
- 🔍 **详细信息查看** - 查看主机的实时指标和历史趋势

#### 4. **智能告警**
- 🚨 **多维度告警** - CPU、内存、磁盘超阈值自动告警
- 📌 **状态变更追踪** - 主机上线/下线自动记录
- ⏰ **精确到秒的时间记录** - YYYY-MM-DD HH:MM:SS格式
- 🔔 **告警信息展示**
  - 主机管理页：最新5条（可查看全部）
  - 监控大屏：全部显示，时间倒序
- 🎨 **颜色分级提示** - 红色（危险）、黄色（警告）、绿色（正常）

#### 5. **数据采集机制**
- 🔄 **双模式采集**
  - **Agent模式**：高性能、低延迟（优先）
  - **Ansible模式**：无Agent降级方案（备用）
- ⚡ **高频采集** - 后端每10秒采集一次
- 📡 **自动降级** - Agent失败时自动切换到Ansible
- 🔐 **密码加密存储** - 使用Fernet加密算法保护凭证

#### 6. **历史数据管理**
- 💾 **灵活保留策略** - 支持7天/30天/90天/永久保留
- 📈 **趋势图表** - ECharts可视化，支持缩放和数据采样
- 🕐 **自定义时间范围** - 查看任意时间段的历史数据
- ⏸️ **暂停刷新** - 图表支持暂停/恢复功能，便于分析

---

## 系统截图

### 主机管理页面
![主机管理页面](screenshots/image-20251104103434277.png)

![主机管理页面](screenshots/image-20251104103511288.png)

![主机管理页面](screenshots/image-20251104103546142.png)

![主机管理页面](screenshots/image-20251104103608761.png)

### 监控大屏
![监控大屏](screenshots/image-20251104103640104.png)



---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         监控中心 (Docker容器)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Web服务    │  │  数据采集器   │  │   定时任务   │          │
│  │   Flask      │  │  Collector   │  │  Scheduler   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│         │                 │                  │                   │
│  ┌──────────────────────────────────────────────────┐          │
│  │            SQLite 数据库 (持久化存储)              │          │
│  └──────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                            │
                            │ SSH + HTTP
                            ↓
    ┌───────────────────────────────────────────────────┐
    │              被监控服务器集群                        │
    │                                                     │
    │  ┌─────────────┐  ┌─────────────┐  ┌────────────┐│
    │  │ 服务器 1     │  │ 服务器 2     │  │ 服务器 N    ││
    │  │             │  │             │  │            ││
    │  │ Mini Agent  │  │ Mini Agent  │  │ Mini Agent ││
    │  │ :9100       │  │ :9100       │  │ :9100      ││
    │  └─────────────┘  └─────────────┘  └────────────┘│
    └───────────────────────────────────────────────────┘
```

### 工作流程

1. **主机添加** → 用户在Web界面添加主机信息
2. **Agent部署** → 系统通过SSH自动部署Mini Agent（Python HTTP服务）
3. **数据采集** → 定时任务每10秒采集一次数据
   - 优先从Agent采集（HTTP请求，2秒超时）
   - Agent失败则降级到Ansible SSH采集
4. **数据存储** → 采集的数据写入SQLite数据库
5. **告警检测** → 检查指标是否超过阈值，生成告警
6. **状态追踪** → 记录主机上线/下线状态变更
7. **前端展示** → Web界面每0.5秒刷新显示最新数据

---

## 技术栈

### 后端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.9+ | 主要编程语言 |
| **Flask** | 2.3.3 | Web框架 |
| **Flask-CORS** | 4.0.0 | 跨域请求处理 |
| **APScheduler** | 3.10.4 | 定时任务调度 |
| **Requests** | 2.31.0 | HTTP客户端 |
| **Cryptography** | 41.0.4 | 密码加密 |
| **Ansible** | - | SSH自动化工具 |
| **SQLite** | 3 | 嵌入式数据库 |

### 前端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| **Bootstrap** | 5.3.0 | UI框架 |
| **Bootstrap Icons** | 1.10.5 | 图标库 |
| **ECharts** | 5.4.3 | 数据可视化 |
| **JavaScript (ES6+)** | - | 前端交互逻辑 |

### 基础设施

| 技术 | 用途 |
|------|------|
| **Docker** | 容器化部署 |
| **Docker Compose** | 容器编排 |
| **Systemd** | Agent服务管理 |

---

## 快速开始

### 前置要求

- Docker 和 Docker Compose
- 被监控服务器需要开放 SSH (默认22端口)
- 被监控服务器需要开放 9100 端口（Agent通信）

### 一键启动

```bash
# 1. 克隆项目
git clone <repository-url>
cd monitor-system

# 2. 启动服务
docker-compose up -d --build

# 3. 访问系统
# 主机管理: http://your-server-ip/
# 监控大屏: http://your-server-ip/dashboard
```

### 添加第一台主机

1. 打开主机管理页面
2. 点击"添加主机"按钮
3. 填写以下信息：
   - **IP地址**: 被监控服务器的IP
   - **SSH端口**: 默认22
   - **用户名**: SSH登录用户（建议root）
   - **密码**: SSH登录密码
   - **备注**: 主机描述（可选）
   - **告警阈值**: 使用默认或自定义
4. 点击"添加"，系统将自动部署Agent并开始监控

---

## 详细安装

### 方式一：Docker部署（推荐）

#### 1. 构建镜像

```bash
cd monitor-system
docker-compose build
```

#### 2. 启动容器

```bash
docker-compose up -d
```

#### 3. 查看日志

```bash
docker-compose logs -f
```

#### 4. 停止服务

```bash
docker-compose down
```

### 方式二：本地运行

#### 1. 安装系统依赖

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3.9 python3-pip ansible sshpass

# CentOS/RHEL
sudo yum install -y python39 python39-pip ansible sshpass
```

#### 2. 安装Python依赖

```bash
pip3 install -r requirements.txt
```

#### 3. 启动服务

```bash
python3 app.py
```

#### 4. 访问系统

```
http://localhost/
```

---

## 功能说明

### 1. 主机管理页面

**访问地址**: `http://your-server-ip/`

#### 功能模块

##### 1.1 主机列表
- 显示所有已添加的主机
- 实时状态指示（在线/离线/初始化中）
- CPU、内存、磁盘使用率实时显示
- 支持查看详情、编辑、删除操作

##### 1.2 添加主机
- **基础信息**
  - IP地址（必填）
  - SSH端口（默认22）
  - 用户名（必填）
  - 密码（必填，加密存储）
  - 备注（可选）

- **告警阈值**
  - 使用默认阈值（CPU 80%、内存85%、磁盘90%）
  - 自定义阈值

##### 1.3 主机详情
- **实时指标**
  - CPU、内存、磁盘当前值
  - 系统负载（1min、5min、15min）
  - 网络速度（上传/下载）
  - 运行时间

- **历史趋势图**
  - 支持1小时、6小时、24小时、7天、自定义时间范围
  - CPU、内存、磁盘三线图
  - 支持缩放、数据采样
  - 暂停/恢复刷新功能

##### 1.4 活跃告警
- 显示最新5条告警
- 超过5条显示"查看全部"链接
- 红色（严重）、黄色（警告）分级提示

##### 1.5 主机状态变更
- 显示最新5条状态变更记录
- 绿色（上线）、灰色（离线）、黄色（初始化中）
- 精确到秒的时间记录

### 2. 监控大屏

**访问地址**: `http://your-server-ip/dashboard`

#### 设计规格
- **分辨率**: 1920x1080 (16:9)
- **自动缩放**: 适配各种屏幕尺寸
- **刷新频率**: 每0.5秒实时更新

#### 布局结构

```
┌─────────────────────────────────────────────────────────────┐
│ 顶部概览区 (6个卡片)                              当前时间   │
│ [在线主机] [平均CPU] [平均内存] [平均磁盘] [总网速] [告警]  │
├─────────────┬─────────────────────────────┬──────────────────┤
│             │    中间选中主机详情区         │                  │
│             ├─────────┬─────────┬─────────┤                  │
│             │  CPU    │  内存   │  磁盘   │                  │
│  左侧       │  仪表盘 │  仪表盘 │  仪表盘 │   右侧           │
│  主机       ├─────────────────────────────┤   告警           │
│  列表       │   资源使用趋势图 (1小时)     │   信息           │
│  (滚动)     │   CPU / 内存 / 磁盘          │   流             │
│             ├─────────────────────────────┤   (滚动)         │
│             │   网络流量图                 │                  │
│             │   上传 / 下载 速度波动       │                  │
└─────────────┴─────────────────────────────┴──────────────────┘
```

#### 顶部概览卡片

| 卡片 | 内容 | 说明 |
|------|------|------|
| 在线主机 | X/Y | X=在线数, Y=总数 |
| 平均CPU | XX.X% | 所有在线主机平均CPU使用率 |
| 平均内存 | XX.X% | 所有在线主机平均内存使用率 |
| 平均磁盘 | XX.X% | 所有在线主机平均磁盘使用率 |
| 总网速 | ↓XX.XX / ↑XX.XX | 总下载速度 / 总上传速度 (MB/s) |
| 告警信息 | XXX | 活跃告警数 + 主机状态变更数 |

#### 左侧主机列表
- **排序**: IP地址升序
- **显示内容**:
  - IP地址
  - 备注
  - 在线状态徽章
  - CPU/内存/磁盘使用率
  - 实时网速（上传/下载）
- **交互**: 点击选中主机，中间区域显示该主机详情

#### 中间详情区
- **仪表盘**: 三个圆形仪表盘，显示CPU/内存/磁盘当前值
- **趋势图**: 最近1小时的历史数据曲线
- **网络流量图**: 实时网速波动图（最近20个数据点）

#### 右侧告警信息
- **内容**: 活跃告警 + 主机状态变更
- **排序**: 时间倒序（最新的在最上面）
- **显示**: 全部记录，支持滚动查看
- **样式**:
  - 红色：严重告警（超阈值10%以上）
  - 黄色：警告（超阈值10%以内）
  - 绿色：主机上线
  - 灰色：主机离线

---

## API文档

### 主机管理

#### 获取所有主机
```http
GET /api/hosts
```

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "ip": "192.168.1.100",
      "port": 22,
      "username": "root",
      "description": "Web服务器",
      "status": "online",
      "cpu_threshold": 80,
      "mem_threshold": 85,
      "disk_threshold": 90,
      "created_at": "2025-11-01 10:00:00",
      "latest_metric": {
        "cpu_usage": 45.2,
        "mem_usage": 62.8,
        "disk_usage": 55.3,
        "net_speed_down": 2.34,
        "net_speed_up": 1.12
      }
    }
  ]
}
```

#### 添加主机
```http
POST /api/hosts
Content-Type: application/json

{
  "ip": "192.168.1.100",
  "port": 22,
  "username": "root",
  "password": "your-password",
  "description": "Web服务器",
  "cpu_threshold": 80,
  "mem_threshold": 85,
  "disk_threshold": 90
}
```

#### 删除主机
```http
DELETE /api/hosts/{host_id}
```

#### 更新主机
```http
PUT /api/hosts/{host_id}
Content-Type: application/json

{
  "port": 22,
  "username": "root",
  "password": "new-password",
  "description": "更新后的备注",
  "cpu_threshold": 85,
  "mem_threshold": 90,
  "disk_threshold": 95
}
```

### 监控数据

#### 获取主机历史数据
```http
GET /api/metrics/{host_id}?hours=1&start=2025-11-01%2010:00:00&end=2025-11-01%2020:00:00
```

**参数**:
- `hours`: 最近N小时（可选）
- `start`: 开始时间（可选，格式: YYYY-MM-DD HH:MM:SS）
- `end`: 结束时间（可选）

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "timestamp": "2025-11-02 14:30:00",
      "cpu_usage": 45.2,
      "mem_usage": 62.8,
      "disk_usage": 55.3,
      "load_avg": "1.2, 1.5, 1.8",
      "net_speed_down": 2.34,
      "net_speed_up": 1.12
    }
  ]
}
```

### 告警管理

#### 获取活跃告警
```http
GET /api/alerts
```

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "host_id": 1,
      "ip": "192.168.1.100",
      "alert_type": "cpu",
      "current_value": 92.5,
      "threshold": 80,
      "created_at": "2025-11-02 14:35:22"
    }
  ]
}
```

#### 获取状态变更记录
```http
GET /api/status-changes?limit=10
```

**参数**:
- `limit`: 返回条数（可选，不传则返回全部）

### 监控大屏API

#### 获取概览数据
```http
GET /api/dashboard/overview
```

#### 获取所有主机指标
```http
GET /api/dashboard/hosts
```

#### 获取主机历史数据
```http
GET /api/dashboard/history/{host_id}?hours=1
```

---

## 配置说明

### config.py 配置项

```python
class Config:
    # 数据采集间隔（秒）
    COLLECT_INTERVAL = 10
    
    # 默认告警阈值
    DEFAULT_CPU_THRESHOLD = 80      # CPU使用率超过80%告警
    DEFAULT_MEM_THRESHOLD = 85      # 内存使用率超过85%告警
    DEFAULT_DISK_THRESHOLD = 90     # 磁盘使用率超过90%告警
    
    # 历史数据保留策略（天）
    DATA_RETENTION_OPTIONS = [7, 30, 90, -1]  # -1表示不限制
    DEFAULT_DATA_RETENTION = 30     # 默认保留30天
    
    # 加密密钥（重要！生产环境请修改）
    ENCRYPTION_KEY = 'your-encryption-key-here'
```

### Docker环境变量

编辑 `docker-compose.yml`:

```yaml
environment:
  - TZ=Asia/Shanghai              # 时区设置
  - SECRET_KEY=your-secret-key    # Flask密钥
  - ENCRYPTION_KEY=your-enc-key   # 加密密钥
```

### Agent配置

Agent默认配置（`network_agent.py`）:
- 监听端口: `9100`
- 监听地址: `0.0.0.0`
- 主网卡自动检测: 优先级 `eth*` > `ens*` > `eno*` > `enp*`

---

## 数据库结构

### hosts（主机表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 主机ID |
| ip | TEXT UNIQUE | IP地址 |
| port | INTEGER | SSH端口 |
| username | TEXT | SSH用户名 |
| password | TEXT | 加密后的密码 |
| description | TEXT | 主机备注 |
| status | TEXT | 状态（online/offline/initializing） |
| cpu_threshold | INTEGER | CPU告警阈值 |
| mem_threshold | INTEGER | 内存告警阈值 |
| disk_threshold | INTEGER | 磁盘告警阈值 |
| created_at | TIMESTAMP | 创建时间 |

### metrics（监控数据表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 记录ID |
| host_id | INTEGER | 主机ID（外键） |
| timestamp | TIMESTAMP | 采集时间 |
| cpu_usage | REAL | CPU使用率(%) |
| mem_total | INTEGER | 内存总量(MB) |
| mem_used | INTEGER | 已用内存(MB) |
| mem_usage | REAL | 内存使用率(%) |
| disk_total | INTEGER | 磁盘总量(MB) |
| disk_used | INTEGER | 已用磁盘(MB) |
| disk_usage | REAL | 磁盘使用率(%) |
| load_avg | TEXT | 系统负载 |
| uptime | TEXT | 运行时间 |
| net_bytes_recv | INTEGER | 累计接收字节数 |
| net_bytes_sent | INTEGER | 累计发送字节数 |
| net_speed_down | REAL | 下载速度(MB/s) |
| net_speed_up | REAL | 上传速度(MB/s) |

### alerts（告警表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 告警ID |
| host_id | INTEGER | 主机ID |
| alert_type | TEXT | 告警类型（cpu/memory/disk） |
| threshold | REAL | 阈值 |
| current_value | REAL | 当前值 |
| created_at | TIMESTAMP | 创建时间 |

### host_status_changes（状态变更表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 记录ID |
| host_id | INTEGER | 主机ID |
| old_status | TEXT | 原状态 |
| new_status | TEXT | 新状态 |
| changed_at | TIMESTAMP | 变更时间 |

---

## 常见问题

### 1. 添加主机后一直显示"初始化中"

**原因**:
- 目标主机SSH无法连接
- 目标主机防火墙阻止9100端口
- Agent部署失败

**排查步骤**:
```bash
# 1. 检查SSH连通性
ssh username@target-ip -p 22

# 2. 检查9100端口是否开放
telnet target-ip 9100

# 3. 查看容器日志
docker-compose logs -f

# 4. 手动测试Agent
curl http://target-ip:9100/health
```

### 2. 数据不更新

**原因**:
- 定时任务未运行
- Agent服务停止
- 网络连接问题

**解决方法**:
```bash
# 1. 重启容器
docker-compose restart

# 2. 检查被监控主机Agent状态
systemctl status network-agent

# 3. 重启Agent
systemctl restart network-agent
```

### 3. 密码加密失败

**原因**: ENCRYPTION_KEY未设置或被修改

**解决方法**:
```bash
# 确保环境变量一致
export ENCRYPTION_KEY='your-key-here'

# 或在docker-compose.yml中设置
environment:
  - ENCRYPTION_KEY=your-key-here
```

### 4. 历史数据过多导致性能下降

**解决方法**:
```sql
-- 手动清理30天前的数据
DELETE FROM metrics WHERE timestamp < datetime('now', '-30 days');

-- 或者修改配置文件中的保留策略
DEFAULT_DATA_RETENTION = 7  # 改为7天
```

### 5. Docker容器无法访问被监控主机

**原因**: 网络隔离或防火墙

**解决方法**:
```bash
# 使用host网络模式（修改docker-compose.yml）
network_mode: "host"

# 或者确保容器网络可以访问目标主机
docker network inspect monitor-network
```

---

## 更新日志

### v1.0.0 (2025-11-02)

#### 新增功能
- ✨ 实现主机管理功能（增删改查）
- ✨ 实现实时监控数据采集（每10秒）
- ✨ 实现监控大屏（1920x1080，0.5秒刷新）
- ✨ 实现智能告警系统
- ✨ 实现主机状态变更追踪
- ✨ 实现历史数据趋势图表
- ✨ 实现Mini Agent自动部署
- ✨ 实现双模式数据采集（Agent + Ansible）

#### 优化改进
- 🎨 优化大屏布局，确保底部对齐
- 🎨 优化卡片紧凑化设计（内边距12-24px）
- ⚡ 优化前端刷新频率（0.5秒实时更新）
- ⚡ 优化IP地址排序（升序排列）
- ⚡ 优化告警信息排序（时间倒序）
- 🔒 优化密码加密存储（Fernet算法）

#### 修复问题
- 🐛 修复告警信息显示条数限制问题
- 🐛 修复时区问题（UTC转本地时间）
- 🐛 修复网速单位颜色显示问题
- 🐛 修复模板变更后需要重新构建镜像的问题

---

## 贡献指南

欢迎提交Issue和Pull Request！

### 开发流程

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

### 代码规范

- Python代码遵循 PEP 8
- 前端代码使用ES6+语法
- 提交信息使用约定式提交格式

---

## 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

---

## 联系方式

- **作者**: tan91
- **GitHub**: [https://github.com/NUDTTAN91](https://github.com/NUDTTAN91)
- **博客**: [https://blog.csdn.net/ZXW_NUDT](https://blog.csdn.net/ZXW_NUDT)
- **问题反馈**: [Issues](https://github.com/NUDTTAN91/server-monitor/issues)

---

## 致谢

感谢以下开源项目：

- [Flask](https://flask.palletsprojects.com/) - Web框架
- [ECharts](https://echarts.apache.org/) - 数据可视化
- [Bootstrap](https://getbootstrap.com/) - UI框架
- [Ansible](https://www.ansible.com/) - 自动化工具

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个Star吧！⭐**

</div>
