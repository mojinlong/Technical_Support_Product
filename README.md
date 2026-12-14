# 模型调用测试台

面向售后技术支持的单页模型调用测试工具：在页面切换不同模型、选择协议与鉴权方式、填写 API Key 与模型 ID，发起调用并直观查看各模型的返回结果、耗时与错误信息。

## 文件结构

```
model-test-tool/
├── index.html   # 单页前端（无构建、无第三方依赖，直接浏览器打开）
├── proxy.py     # 本地代理（Python 标准库，规避浏览器 CORS 限制）
└── start.sh     # 一键启动脚本（启动代理 + 打开页面）
```

## 快速开始

### 一键启动（推荐）

```bash
cd model-test-tool
./start.sh                 # 默认端口 8765
./start.sh 9000            # 指定端口
```

脚本会自动启动本地代理并打开页面，按 Ctrl+C 停止代理。

### 手动启动

```bash
cd model-test-tool
python3 proxy.py                 # 默认 http://127.0.0.1:8765
# 或指定端口
python3 proxy.py --port 9000
```

然后直接用浏览器打开 `index.html`，或 `open index.html`。

### 3. 配置并调用

1. 页面右上角确认代理地址为 `http://127.0.0.1:8765`（启动后显示"代理已连接"）。
2. 选择**协议**：Chat Completions / Responses / Messages / Gemini / 模型列表。
3. 选择**鉴权方式**：Bearer / x-api-key / URL ?key= / 无鉴权。
4. 填写 **API Key**、**模型 ID**、**Base URL**（默认 `https://api.aionly.com`）。
5. 填写测试内容，点击「发起调用」。

## 支持协议速查

| 协议 | 路径 | 鉴权头 | 说明 |
|------|------|--------|------|
| Chat Completions | `/v1/chat/completions` | `Authorization: Bearer` | OpenAI 兼容，绝大多数文本/多模态 |
| Responses | `/v1/responses` | `Authorization: Bearer` | 仅 GPT 及兼容 Responses 的模型 |
| Messages | `/v1/messages` | `x-api-key` | Anthropic 兼容，Claude 全系 |
| Gemini | `/v1beta/models/{model}:generateContent` | URL `?key=` | Gemini 系列 |
| 模型列表 | `/v1/models`（GET） | `Authorization: Bearer` | 查询可用模型 |

## 说明

- 历史记录存于浏览器 `localStorage`，最多保留 500 条，支持分页展示（默认每页 10 条，可选 10/20/50/100），点击历史行可一键回填复现。
- 高级参数支持 system prompt、temperature、top_p、max_tokens，以及额外 JSON 参数（如思考参数 `reasoning_effort` / `thinking` / `enable_thinking`）。
- 测试内容支持直接粘贴 JSON 结构（多模态请求），工具会自动识别并解析为真正的数组/对象结构，而非转义字符串。
- 每次调用展示：成功/失败徽标、模型名、耗时、token 用量、HTTP 状态码、可展开的请求详情与原始响应。
