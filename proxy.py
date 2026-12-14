#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模型调用测试台 - 本地代理
用途：解决浏览器直连 API 的 CORS 跨域问题，并中转请求。

用法：
    python3 proxy.py            # 默认监听 127.0.0.1:8765
    python3 proxy.py --port 9000

无第三方依赖，仅用标准库。
前端请求协议：
    POST http://127.0.0.1:8765/proxy
    Content-Type: application/json

    请求体字段：
        url     : 完整目标地址，如 https://api.aionly.com/v1/chat/completions
        method  : 默认 POST，可选 GET
        headers : 鉴权头等，例如 {"Authorization": "Bearer sk-xxx"} 或 {"x-api-key": "sk-xxx"}
        body    : 请求体（可选）
        stream  : 是否流式（可选，默认 false）

    响应：直接透传目标服务的 HTTP 状态码、响应头、响应体。
"""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError


ALLOWED_METHODS = {"GET", "POST"}


def do_target_call(url, method, headers, body_bytes, stream):
    """向目标服务发起请求，返回 (status, headers_dict, raw_body_bytes)。"""
    req_headers = {k: v for k, v in (headers or {}).items() if k and v}
    if not req_headers.get("Content-Type") and body_bytes:
        req_headers["Content-Type"] = "application/json"

    req = urlrequest.Request(url, data=body_bytes, method=method, headers=req_headers)

    # 对于非流式，一次性读取全部响应体
    try:
        with urlrequest.urlopen(req, timeout=300) as resp:
            status = resp.getcode()
            resp_headers = dict(resp.headers.items())
            raw = resp.read()
            return status, resp_headers, raw
    except HTTPError as e:
        # HTTPError 也是响应，透传其状态码和内容
        raw = e.read()
        return e.code, dict(e.headers.items()), raw
    except URLError as e:
        return 502, {}, json.dumps(
            {"error": {"message": f"无法连接目标服务: {e.reason}", "type": "proxy_error"}}
        ).encode("utf-8")


class ProxyHandler(BaseHTTPRequestHandler):
    server_version = "ModelTestProxy/1.0"

    def _send(self, status, content_type, body):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            self._send(200, "application/json", '{"ok": true}')
            return
        self._send(404, "application/json", '{"error": "not found"}')

    def do_POST(self):
        if self.path != "/proxy":
            self._send(404, "application/json", '{"error": "not found"}')
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length else b""

        try:
            payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except json.JSONDecodeError:
            self._send(400, "application/json",
                       '{"error": {"message": "请求体不是合法 JSON", "type": "invalid_request"}}')
            return

        url = payload.get("url")
        if not url or not url.startswith(("http://", "https://")):
            self._send(400, "application/json",
                       '{"error": {"message": "缺少合法的 url 字段", "type": "invalid_request"}}')
            return

        method = (payload.get("method") or "POST").upper()
        if method not in ALLOWED_METHODS:
            self._send(400, "application/json",
                       '{"error": {"message": "method 仅支持 GET/POST", "type": "invalid_request"}}')
            return

        headers = payload.get("headers") or {}
        body = payload.get("body")
        stream = bool(payload.get("stream", False))

        body_bytes = None
        if body is not None:
            if isinstance(body, (dict, list)):
                body_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
            elif isinstance(body, str):
                body_bytes = body.encode("utf-8")
            else:
                body_bytes = body

        try:
            status, resp_headers, raw = do_target_call(url, method, headers, body_bytes, stream)
        except Exception as e:  # noqa: BLE001
            self._send(500, "application/json",
                       json.dumps({"error": {"message": f"代理内部错误: {e}", "type": "proxy_error"}}, ensure_ascii=False))
            return

        ctype = resp_headers.get("Content-Type", "application/json")
        self._send(status, ctype, raw)

    def log_message(self, format, *args):  # noqa: A002
        sys.stderr.write("[proxy] %s - %s\n" % (self.address_string(), format % args))


def main():
    parser = argparse.ArgumentParser(description="模型调用测试台本地代理")
    parser.add_argument("--port", type=int, default=8765, help="监听端口，默认 8765")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ProxyHandler)
    print(f"代理已启动: http://{args.host}:{args.port}")
    print("前端将请求 POST /proxy 进行中转。按 Ctrl+C 退出。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n代理已停止。")
        server.server_close()


if __name__ == "__main__":
    main()
