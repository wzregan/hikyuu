#!/bin/bash
# Hikyuu 回测数据可视化平台 - 启动脚本

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVER_DIR="$SCRIPT_DIR/server"

# 默认参数
DATA_DIR="${1:-$(dirname "$SCRIPT_DIR")/export_data}"
PORT="${2:-8889}"

# 修复 macOS 上 DYLD_LIBRARY_PATH 导致的 SSL 冲突
if [[ "$(uname)" == "Darwin" ]]; then
    export DYLD_LIBRARY_PATH=/opt/homebrew/opt/openssl@3/lib
fi

echo "🚀 Hikyuu 回测数据可视化平台"
echo "   数据目录: $DATA_DIR"
echo "   服务端口: $PORT"
echo "   访问地址: http://localhost:$PORT"
echo ""

cd "$SERVER_DIR"
python3 app.py --data-dir "$DATA_DIR" --port "$PORT"
