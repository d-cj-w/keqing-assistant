# 可卿 · 私人助理

一个自带网页界面的 AI 助理：FastAPI 后端藏 API Key 并以 SSE 流式转发 DeepSeek，前端是单页 PWA（宣纸底、绛红气泡、圆形头像）。

## 部署

平台新建服务指向本仓库，自动识别根目录 `Dockerfile` 构建。

环境变量：

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | 是 | DeepSeek 密钥，服务端持有 |
| `PERSONA` | 否 | `assistant`（默认）或 `qinkeqing` |
| `PORT` | 平台注入 | 不填默认 8000 |

## 本地跑

```bash
pip install -r requirements-docker.txt
python server.py
```

## 结构

```
server.py              后端：人设、SSE 转发、静态托管
prepare_assets.py      构建时生成各尺寸图标
index.html             前端全部界面（构建时归位到 web/）
Dockerfile             容器构建
```
