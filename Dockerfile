FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install -r requirements-docker.txt

COPY . .

# 前端文件在仓库根目录，构建时归位到 web/（本地开发时它们本来就在 web/ 下）
RUN mkdir -p web && for f in index.html sw.js manifest.webmanifest avatar.png \
      icon-192.png icon-512.png apple-touch-icon.png icon-maskable-512.png; do \
      if [ -f "$f" ]; then mv -f "$f" web/; fi; \
    done

# 有 web/avatar.png 就派生出各尺寸图标；没有则跳过
RUN python prepare_assets.py

ENV PORT=8000
EXPOSE 8000

# 云端把 DEEPSEEK_API_KEY / PERSONA 设为环境变量即可，无需改 config.json
CMD ["python", "server.py"]
