#!/bin/bash
set -e

echo "🔧 检查并安装 Python 依赖..."
cd /home/thomas/dev/workspace/fp/f-pw

# 检查是否在虚拟环境中
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo "⚠️  不在虚拟环境中，尝试创建/激活..."
    if [[ ! -d ".venv" ]]; then
        python3 -m venv .venv
    fi
    source .venv/bin/activate
fi

# 安装依赖
echo "📦 安装 CDK 依赖..."
pip install -q -r requirements.txt

# 部署
echo "🚀 部署 USDT stack 到 PROD..."
DEPL_ENV=prod npx cdk deploy USDT --require-approval never

echo "✅ 部署完成！"
