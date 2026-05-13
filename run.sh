#!/bin/bash
cd "$(dirname "$0")"

echo "========================================="
echo "  智能文件传输系统"
echo "  Intelligent File Transfer System"
echo "========================================="

# Create uploads dir
mkdir -p backend/uploads

# Setup venv if needed
if [ ! -d "venv" ]; then
    echo "正在创建虚拟环境..."
    python3 -m venv venv
    venv/bin/pip install -r requirements.txt -q
fi

echo ""
echo "启动服务: http://0.0.0.0:8000"
echo "默认管理员: admin / admin123"
echo ""

venv/bin/python backend/main.py
