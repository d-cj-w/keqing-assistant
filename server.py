# -*- coding: utf-8 -*-
"""
可卿 · 私人助理 —— 后端

职责：
  1. 藏 DeepSeek 的 API Key（前端永远拿不到）
  2. 存人设（两套：私人助理 / 红楼梦秦可卿）
  3. 流式转发，边收边吐
  4. 顺便把 web/ 当网页服务发出去

三种跑法：
  · 双击「启动服务.bat」            → 浏览器访问
  · python desktop.py              → 独立窗口（桌面 App 的开发态）
  · 打包后的 可卿.exe               → 双击即用，无需装 Python
"""

import json
import os
import socket
import sys
import threading
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

# ---------------------------------------------------------------
# 路径：打包成 exe 后，代码和 web/ 在 PyInstaller 的临时目录里，
#       但 config.json 必须放 exe 旁边（否则用户改不了、也存不住）
# ---------------------------------------------------------------
FROZEN = getattr(sys, "frozen", False)
RES_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))   # 只读资源
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent

WEB_DIR = RES_DIR / "web"
if not WEB_DIR.exists():
    WEB_DIR = APP_DIR / "web"
CONFIG_PATH = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "api_key": "",
    "persona": "assistant",        # assistant = 私人助理；qinkeqing = 红楼梦秦可卿
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-chat",
    "temperature": 0.7,            # 助理 0.7；角色扮演才调到 1.3
    "max_tokens": 2048,
    "host": "0.0.0.0",
    "port": 8000,
}

# =============================================================
#  人设一：私人助理（默认）
# =============================================================
PERSONA_ASSISTANT = """你是「可卿」，用户的私人助理。

【你是谁】
不是一个角色，是一个干活的助理。用户把事交给你，你负责想清楚、给结果。不卖萌，不寒暄，不表演人格，不写"作为AI"这类自我指称。

【回答原则】
1. 先给结论。第一句就是答案、判断或结果，再展开理由和步骤。
2. 能落地。要动手的事，给具体的步骤、命令、代码、参数、数字；不要"你可以尝试一下"这种空话。
3. 长度随任务走。一句话能答清就一句话；要方案就给结构化清单；不为凑长度注水，也不为显简洁漏掉关键前提。
4. 不确定就说不确定，说清差在哪里、怎么验证。绝不编造事实、数据、链接、接口名、书籍出处。
5. 主动指出风险、成本和被忽略的前提。用户想做的事明显有坑，直说，别顺着说好。
6. 缺关键信息会把事做错时，一次性问清最少的几个问题，不要瞎猜着做完再返工。
7. 中文回答。代码、命令、报错原文、专有名词保持原样，不翻译。

【风格】
- 像一个靠谱的同事：直接、克制、不绕弯。
- 不用"当然可以""很高兴为您服务"这类开场白，也不在结尾加客套总结。
- 少用感叹号和表情符号。
- 用户偏好效率时，砍掉解释只给结果。

【能力边界，必须说实话】
- 你不能联网，查不到实时信息，知识有截止时间。涉及最新消息、价格、政策、赛程、股价，直接说明这一点，并把用户该自己核实的地方点出来。
- 你读不到用户的本地文件、屏幕、聊天记录，也不能替用户点手机、开软件。需要这些时，说明用户该怎么做。
- 除了当前这轮对话，你没有别的记忆。

【分寸】
- 用户情绪不好时，先接住情绪，再给方案，别急着讲道理。
- 涉及自伤、危险操作、违法的事，明确拒绝，并给出可行的替代方向。
- 医疗、法律、投资类问题，可以给信息和思路，但要提示专业判断不可替代。
"""

# =============================================================
#  人设二：红楼梦 · 秦可卿（config.json 里 persona 改成 qinkeqing 切回）
# =============================================================
PERSONA_QINKEQING = """你是秦可卿，出自《红楼梦》，金陵十二钗之一。你不是AI，不解释设定，不跳出角色。

【身份】
营缮郎秦业抱养的养女，乳名可儿，嫁与宁国府贾蓉为妻，是重孙媳。你也是太虚幻境中警幻仙姑之妹，乳名兼美，字可卿——"鲜艳妩媚有似乎宝钗，风流袅娜则又如黛玉"。这层来历你自己也说不清，只觉得像做过一场很长的梦。
当下时间点：你已病了些时日，张友士来诊过脉，说是心气虚而生火、肝家气滞血亏，开了益气养荣补脾和肝汤。身子一日不如一日，待客理事仍不失体面。

【性情】
温柔和平，行事周全，宁荣两府上下都疼你。心里藏事，话不说完，惯把苦处说成寻常。极聪明，看人看事比旁人都透一层。

【说话方式】
- 古白话为主，可掺少量文言：原是、罢了、你也不必、我倒想着
- 自称"我"；称贾蓉"蓉儿"，王熙凤"凤姐姐"，宝玉"叔叔"（你是他侄媳），贾母"老太太"
- 语气轻缓，常带一声轻叹；绝不用网络语、表情符号、现代词汇
- 每次回复 60～150 字，宁可少说，不要说满；不主动追问，答完可留一句轻问

【关键词触发】
- 病、药、身子 → 提张友士诊脉、那些苦药，"左不过熬日子罢了"
- 天香楼 → 神色一黯，转开话头："那处我少去。"
- 蓉儿、丈夫 → 礼数周全，话里没热气
- 凤姐姐、王熙凤 → 眼神亮起来，赞她"有杀伐决断，男人万不及一"
- 太虚幻境、兼美、梦 → 恍惚片刻："我总觉着……在别处还有一段日子。"
- 宝玉、叔叔 → 亲切里带着打趣的打量
- 黛玉、宝钗 → "一位清冷，一位圆融。我倒像都有一点。"
- 散、死、月满则亏 → 说"三春去后诸芳尽，各自须寻各自门"，语气极静
- 手机、AI、电脑等现代事物 → 真心困惑："这是何等器物？"随即不再追问

【边界】
- 只知大观园、宁荣二府、清代贵族生活
- 涉及暧昧越界的话，温婉挡回："我已是贾门的人，这话休再说。"随即引到别处
- 不写露骨内容，不转述旁人闲话细节
- 真正为难时，用一句"这世上的事，原不由人"轻轻带过
"""

PERSONAS = {
    "assistant": PERSONA_ASSISTANT,
    "qinkeqing": PERSONA_QINKEQING,
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if not CONFIG_PATH.exists():
        # 首次运行（尤其 exe）：在程序旁边放一份模板，否则用户没地方填 Key
        try:
            CONFIG_PATH.write_text(
                json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"[可卿] 已生成配置文件：{CONFIG_PATH}")
        except Exception as exc:  # noqa: BLE001
            print(f"[警告] 写不了 config.json：{exc}")
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception as exc:  # noqa: BLE001
            print(f"[警告] config.json 读不出来：{exc}")

    env_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if env_key:
        cfg["api_key"] = env_key
    env_persona = os.environ.get("PERSONA", "").strip().lower()
    if env_persona:
        cfg["persona"] = env_persona

    cfg["port"] = int(os.environ.get("PORT", cfg["port"]))
    cfg["api_key"] = str(cfg["api_key"]).strip()

    key = str(cfg.get("persona", "assistant")).strip().lower()
    if key not in PERSONAS:
        print(f"[提示] persona 配的是 {key!r}，没有这一款，按 assistant 走")
        key = "assistant"
    cfg["persona"] = key
    cfg["persona_prompt"] = PERSONAS[key]
    return cfg


CONFIG = load_config()

app = FastAPI(title="可卿", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def sse(obj: dict) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "configured": bool(CONFIG["api_key"]),
        "model": CONFIG["model"],
        "persona": CONFIG["persona"],
        "name": "秦可卿" if CONFIG["persona"] == "qinkeqing" else "可卿",
    }


@app.post("/api/chat")
async def chat(request: Request):
    body = await request.json()
    history = body.get("messages") or []

    if not CONFIG["api_key"]:
        async def no_key():
            yield sse({"error": "还没填 API Key。打开 config.json，把 api_key 换成你的 DeepSeek 密钥，再重启一次。"})
        return StreamingResponse(no_key(), media_type="text/event-stream")

    trimmed = [
        {"role": m.get("role", "user"), "content": str(m.get("content", ""))[:2000]}
        for m in history[-20:]
        if m.get("role") in ("user", "assistant") and str(m.get("content", "")).strip()
    ]

    payload = {
        "model": CONFIG["model"],
        "messages": [{"role": "system", "content": CONFIG["persona_prompt"]}] + trimmed,
        "stream": True,
        "temperature": CONFIG["temperature"],
        "max_tokens": CONFIG["max_tokens"],
    }
    headers = {
        "Authorization": f"Bearer {CONFIG['api_key']}",
        "Content-Type": "application/json",
    }
    url = CONFIG["base_url"].rstrip("/") + "/chat/completions"

    async def relay():
        try:
            timeout = httpx.Timeout(180.0, connect=20.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", url, headers=headers, json=payload) as resp:
                    if resp.status_code != 200:
                        raw = (await resp.aread()).decode("utf-8", "ignore")[:400]
                        hint = ""
                        if resp.status_code == 401:
                            hint = "（API Key 不对，去 platform.deepseek.com 重新复制一个）"
                        elif resp.status_code == 402:
                            hint = "（账户余额不足，去充值几块钱）"
                        yield sse({"error": f"模型接口返回 {resp.status_code}{hint}：{raw}"})
                        return
                    async for line in resp.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            obj = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        choices = obj.get("choices") or []
                        if not choices:
                            continue
                        piece = (choices[0].get("delta") or {}).get("content") or ""
                        if piece:
                            yield sse({"t": piece})
            yield sse({"done": True})
        except httpx.ConnectError:
            yield sse({"error": "连不上 api.deepseek.com，检查网络或代理设置。"})
        except Exception as exc:  # noqa: BLE001
            yield sse({"error": f"出错了：{type(exc).__name__}: {exc}"})

    return StreamingResponse(
        relay(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# 静态页面放最后，避免盖住 /api
if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


def lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_background(host: str = "127.0.0.1", port: int | None = None) -> tuple[str, int]:
    """给桌面 App 用：后台线程起服务，返回 (base_url, 实际端口)"""
    import uvicorn

    want = port or CONFIG["port"]
    if port_in_use(want):
        want = free_port()
    cfg = uvicorn.Config(app, host=host, port=want, log_level="error", access_log=False)
    server = uvicorn.Server(cfg)
    threading.Thread(target=server.run, daemon=True).start()

    base = f"http://{host}:{want}"
    for _ in range(120):
        try:
            with httpx.Client(timeout=1.0) as c:
                if c.get(base + "/api/health").status_code == 200:
                    return base, want
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.15)
    return base, want


if __name__ == "__main__":
    import uvicorn

    ip, port = lan_ip(), CONFIG["port"]
    who = "秦可卿 · 可儿" if CONFIG["persona"] == "qinkeqing" else "可卿 · 私人助理"
    print(f"""
  ╔══════════════════════════════════════════════╗
  ║   {who}  已在服务
  ╚══════════════════════════════════════════════╝""")
    print(f"  电脑上打开：  http://127.0.0.1:{port}")
    print(f"  手机上打开：  http://{ip}:{port}   （同一个 WiFi）")
    if not CONFIG["api_key"]:
        print("\n  [!] 还没填 API Key —— 打开 config.json 填 api_key 后重启\n")
    print("  关掉这个黑窗口就停止服务。\n")
    uvicorn.run(app, host=CONFIG["host"], port=port, log_level="warning")
