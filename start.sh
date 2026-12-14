#!/bin/bash
# 模型调用测试台 - 一键启动
# 启动本地代理 + 打开页面
set -e

cd "$(dirname "$0")"

PORT="${1:-8765}"

# 检查是否已有代理在运行
if curl -s "http://127.0.0.1:${PORT}/health" > /dev/null 2>&1; then
  echo "检测到代理已在运行: http://127.0.0.1:${PORT}"
else
  echo "正在启动代理: http://127.0.0.1:${PORT}"
  python3 proxy.py --port "$PORT" &
  PROXY_PID=$!
  # 等待代理就绪
  for i in $(seq 1 20); do
    if curl -s "http://127.0.0.1:${PORT}/health" > /dev/null 2>&1; then
      break
    fi
    sleep 0.3
  done
fi

# 打开页面
if command -v open > /dev/null 2>&1; then
  open "index.html"
else
  echo "请手动用浏览器打开 index.html"
fi

echo ""
echo "========================================"
echo " 模型调用测试台已启动"
echo " 代理地址: http://127.0.0.1:${PORT}"
echo " 页面右上角请确认代理地址一致"
echo " 按 Ctrl+C 停止代理"
echo "========================================"

# 若本次启动了代理，则前台等待以便 Ctrl+C 停止
if [ -n "${PROXY_PID:-}" ]; then
  wait "$PROXY_PID"
fi
