#!/bin/bash
# Mini Agent 部署脚本 (基于Ansible)
# 使用方法: ./deploy_agent.sh <目标机器IP> <用户名> <密码> [SSH端口，默认22]

set -e

# 参数检查
if [ $# -lt 3 ]; then
    echo "使用方法: $0 <IP> <用户名> <密码> [端口]"
    echo "示例: $0 192.168.1.100 root mypassword 22"
    exit 1
fi

TARGET_IP=$1
USERNAME=$2
PASSWORD=$3
PORT=${4:-22}

# 设置环境变量
export ANSIBLE_HOST_KEY_CHECKING=False
export ANSIBLE_DEPRECATION_WARNINGS=False
export ANSIBLE_COMMAND_WARNINGS=False
export ANSIBLE_LOCALHOST_WARNING=False
export ANSIBLE_INVENTORY_UNPARSED_WARNING=False

echo "========================================="
echo " Mini Agent 部署工具 (Ansible)"
echo "========================================="
echo "目标机器: $USERNAME@$TARGET_IP:$PORT"
echo ""

# 1. 检查目标机器连通性
echo "[1/5] 检查目标机器连通性..."
if ! ping -c 1 -W 2 $TARGET_IP > /dev/null 2>&1; then
    echo "错误: 无法ping通目标机器 $TARGET_IP"
    exit 1
fi
echo "✓ 目标机器可达"

# 2. 复制Agent脚本（使用Ansible）
echo ""
echo "[2/5] 复制Agent脚本到目标机器..."
ansible $TARGET_IP -i "$TARGET_IP," -m copy \
    -a "src=network_agent.py dest=/usr/local/bin/network_agent.py mode=0755" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" \
    > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✓ Agent脚本部署成功"
else
    echo "✗ Agent脚本部署失败"
    exit 1
fi

# 3. 复制systemd服务文件（使用Ansible）
echo ""
echo "[3/5] 配置systemd服务..."
ansible $TARGET_IP -i "$TARGET_IP," -m copy \
    -a "src=network-agent.service dest=/etc/systemd/system/network-agent.service mode=0644" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" \
    > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✓ systemd服务配置完成"
else
    echo "✗ systemd服务配置失败"
    exit 1
fi

# 4. 启动Agent服务（使用Ansible）
echo ""
echo "[4/5] 启动Agent服务..."

# 4.1 重载systemd
ansible $TARGET_IP -i "$TARGET_IP," -m shell \
    -a "systemctl daemon-reload" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" \
    > /dev/null 2>&1

# 4.2 启用服务
ansible $TARGET_IP -i "$TARGET_IP," -m shell \
    -a "systemctl enable network-agent" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" \
    > /dev/null 2>&1

# 4.3 启动服务
ansible $TARGET_IP -i "$TARGET_IP," -m shell \
    -a "systemctl restart network-agent" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" \
    > /dev/null 2>&1

# 4.4 检查服务状态
STATUS=$(ansible $TARGET_IP -i "$TARGET_IP," -m shell \
    -a "systemctl is-active network-agent" \
    -u $USERNAME \
    --extra-vars "ansible_password=$PASSWORD ansible_port=$PORT" 2>/dev/null | tail -1)

if [[ "$STATUS" == *"active"* ]]; then
    echo "✓ Agent服务已启动"
else
    echo "✗ Agent服务启动失败"
    echo "状态: $STATUS"
    exit 1
fi

# 5. 验证Agent运行状态
echo ""
echo "[5/5] 验证Agent运行状态..."
sleep 3

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://$TARGET_IP:9100/health 2>/dev/null)

if [ "$HTTP_CODE" = "200" ]; then
    echo "✓ Agent健康检查通过"
    echo ""
    echo "========================================="
    echo " 部署成功！"
    echo "========================================="
    echo "Agent地址: http://$TARGET_IP:9100"
    echo "测试命令:"
    echo "  curl http://$TARGET_IP:9100/health"
    echo "  curl http://$TARGET_IP:9100/metrics"
    echo "  curl http://$TARGET_IP:9100/network"
    echo ""
else
    echo "警告: Agent健康检查失败 (HTTP $HTTP_CODE)"
    echo "请手动检查服务状态:"
    echo "  ansible $TARGET_IP -i '$TARGET_IP,' -m shell -a 'systemctl status network-agent' -u $USERNAME --extra-vars 'ansible_password=$PASSWORD ansible_port=$PORT'"
    echo "  ansible $TARGET_IP -i '$TARGET_IP,' -m shell -a 'journalctl -u network-agent -n 50' -u $USERNAME --extra-vars 'ansible_password=$PASSWORD ansible_port=$PORT'"
fi

echo ""
echo "提示: 如需卸载Agent，执行以下命令:"
echo "  ansible $TARGET_IP -i '$TARGET_IP,' -m shell -a 'systemctl stop network-agent && systemctl disable network-agent' -u $USERNAME --extra-vars 'ansible_password=$PASSWORD ansible_port=$PORT'"
echo "  ansible $TARGET_IP -i '$TARGET_IP,' -m file -a 'path=/usr/local/bin/network_agent.py state=absent' -u $USERNAME --extra-vars 'ansible_password=$PASSWORD ansible_port=$PORT'"
echo "  ansible $TARGET_IP -i '$TARGET_IP,' -m file -a 'path=/etc/systemd/system/network-agent.service state=absent' -u $USERNAME --extra-vars 'ansible_password=$PASSWORD ansible_port=$PORT'"
