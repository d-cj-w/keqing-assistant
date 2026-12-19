# -*- coding: utf-8 -*-
"""构建时把 web/avatar.png 派生成各尺寸图标。

只在有头像时执行；没有头像也能正常启动，前端会退回文字头像。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
WEB = BASE / "web"
src = WEB / "avatar.png"

# 仓库里没有头像图时，从素材链接取一次（取不到就跳过，前端自动退回文字头像）
if not src.exists():
    try:
        import urllib.request
        WEB.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve("https://aka.doubaocdn.com/s/LfeOffCGKr", src)
        print("[assets] 已从素材链接取到头像")
    except Exception as exc:  # noqa: BLE001
        print("[assets] 取头像失败：", exc)

if not src.exists():
    print("[assets] 没找到 web/avatar.png，跳过图标生成（前端用文字头像）")
    sys.exit(0)

img = Image.open(src).convert("RGB")

for name, size in {"icon-192.png": 192, "apple-touch-icon.png": 180}.items():
    img.resize((size, size), Image.LANCZOS).save(WEB / name, optimize=True)
img.resize((512, 512), Image.LANCZOS).save(WEB / "icon-512.png", optimize=True)

# 可遮罩图标：绛红底 + 圆形头像，留出系统裁切安全区
S = 512
AV = 374
canvas = Image.new("RGB", (S, S), (139, 31, 47))
avatar = img.resize((AV, AV), Image.LANCZOS)
mask = Image.new("L", (AV, AV), 0)
ImageDraw.Draw(mask).ellipse((0, 0, AV - 1, AV - 1), fill=255)
canvas.paste(avatar, ((S - AV) // 2, (S - AV) // 2), mask)
canvas.save(WEB / "icon-maskable-512.png", optimize=True)

print("[assets] 图标生成完成")
