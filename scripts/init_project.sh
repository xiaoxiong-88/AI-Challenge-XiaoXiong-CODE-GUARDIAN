#!/bin/bash

# Code-Guardian 项目初始化脚本

set -e

echo "🛡️ Initializing Code-Guardian..."

# 检查Python版本
python_version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1-2)
required_version="3.10"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python $required_version or higher is required"
    exit 1
fi

echo "✅ Python version check passed"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate 2>/dev/null || . venv/Scripts/activate

# 升级pip
echo "📥 Upgrading pip..."
pip install --upgrade pip

# 安装依赖
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# 创建日志目录
mkdir -p logs data

# 复制.env文件
if [ ! -f ".env" ]; then
    echo "⚙️ Creating .env file..."
    cp .env.example .env
    echo "⚠️ Please edit .env file with your configuration"
fi

# 初始化数据库
echo "💾 Initializing database..."
python -c "from storage.database import init_db; init_db()"

echo ""
echo "✅ Initialization complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys and configuration"
echo "2. Run 'make run-api' to start the API server"
echo "3. Run 'make run-ui' to start the Streamlit UI"
echo ""
