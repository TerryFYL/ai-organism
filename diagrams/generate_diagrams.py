#!/usr/bin/env python3
"""
AI 有机体架构图生成器
风格：米白色白板手绘，深青蓝 #1a6880 + 橙色 #e8820a
用途：GitHub 开源仓库配图
"""
import os
import sys
import json
import base64
import time
import requests
from pathlib import Path

# ── API 配置（读 .env）──────────────────────────────
def load_env():
    env_path = Path.home() / ".openclaw/credentials/.env"
    env = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                env[k.strip()] = v.strip().strip('"')
    return env

ENV = load_env()
API_KEY   = ENV.get("AICODECAT_GEMINI_API_KEY", "")
BASE_URL  = ENV.get("AICODECAT_GEMINI_BASE_URL", "https://aicode.cat")
MODEL     = ENV.get("AICODECAT_GEMINI_IMAGE_MODEL", "gemini-3-pro-image-preview")
OUTPUT_DIR = Path(__file__).parent

# ── 白板手绘风格前缀 ────────────────────────────────
STYLE = (
    "白板手绘风格架构示意图，米白色白板纹理背景，深灰粗标记笔手写线条，"
    "配色：深青蓝 #1a6880 作为主色块，橙色 #e8820a 作为强调色，"
    "字体：手写感宋体中文，整体像医学教授在课堂白板上随手画，"
    "线条粗细不均，有轻微抖动感，非电脑矢量规整风格，"
    "必须包含：主元素+连接箭头+角落装饰小图标+橙色波浪线强调+细节点缀，"
    "元素密度中高，不要留白过多，纯简体中文标注，禁英文/繁体/真人，"
    "16:9 横版构图，"
)

# ── 两张图的 Prompt ─────────────────────────────────
DIAGRAMS = [
    {
        "filename": "01_architecture.png",
        "title": "AI有机体六大系统架构图",
        "prompt": (
            STYLE +
            "主题：AI 有机体（Personal AI Organism）六大生物系统架构图。"
            "画面中央是一个有机体轮廓（椭圆或人形抽象轮廓），内部分为六个区域，每个区域对应一个系统：\n"
            "① 骨骼系统（Skeleton）—— 左上，标注「规则/Skill/项目群」，用蓝色骨架线条\n"
            "② 神经系统（Neural）—— 正上，标注「记忆/Wiki/联想图」，用橙色神经网络线\n"
            "③ 免疫系统（Immune）—— 右上，标注「红线/安全门控/零编造」，用蓝盾图标\n"
            "④ 代谢系统（Metabolism）—— 左下，标注「同化/折叠/降解」，用循环箭头\n"
            "⑤ 感觉系统（Sensory）—— 正下，标注「邮件神经/微信/信号总线」，用天线图标\n"
            "⑥ 自主神经系统（Autonomic）—— 右下，标注「海马体夜间巩固/进化引擎/定时任务」，用月亮+时钟图标\n"
            "六个系统之间用箭头互联，体现信息流动关系。"
            "标题写在画面顶部：「AI 有机体架构」。"
            "角落装饰：左上角画小DNA螺旋，右下角画小神经元，底部有橙色波浪线。"
        ),
    },
    {
        "filename": "02_flow.png",
        "title": "AI有机体一日数据流协作图",
        "prompt": (
            STYLE +
            "主题：AI 有机体一天内的数据流协作流程图，时间轴从左到右。"
            "分三个时间段，用竖向分隔线划分：\n"
            "【白天 ☀️】左侧：外部信号（邮件/微信/用户输入）→ 感觉系统（信号总线）→ 免疫门控校验 → 写入记忆层。\n"
            "【傍晚 🌆】中间：代谢系统启动，同化→折叠测试→降解冗余，联想图更新，用循环箭头表达。\n"
            "【凌晨02:00 🌙】右侧：海马体夜间巩固，六阶段标注（激活/评分/提取/联想/清理/预激活），用月亮+大脑图标，旁边写「LaunchAgent @02:00」。\n"
            "每个阶段有简短中文标注，整体从左到右形成一个有机体的「一日代谢」感。"
            "标题写在画面顶部：「AI 有机体 · 一日数据流」。"
            "角落装饰：左上角画小闹钟，右下角画睡眠波形（ZZZ），顶部橙色波浪线装饰。"
        ),
    },
]


def generate_image(prompt: str, filename: str) -> Path:
    url = f"{BASE_URL}/v1beta/models/{MODEL}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": API_KEY,
    }
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["image", "text"]},
    }

    print(f"\n🎨 生成：{filename}")
    print(f"   Prompt 长度：{len(prompt)} 字符")

    for attempt in range(1, 3):
        try:
            print(f"   尝试 {attempt}/2 …", end="", flush=True)
            resp = requests.post(url, headers=headers, json=payload, timeout=90)
            resp.raise_for_status()
            data = resp.json()

            # 提取图片 base64
            for part in data["candidates"][0]["content"]["parts"]:
                if "inlineData" in part:
                    b64 = part["inlineData"]["data"]
                    img_bytes = base64.b64decode(b64)
                    out_path = OUTPUT_DIR / filename
                    out_path.write_bytes(img_bytes)
                    print(f" ✅ {len(img_bytes)//1024} KB → {out_path}")
                    return out_path

            print(f" ⚠️ 无图片数据，响应：{json.dumps(data)[:200]}")
        except Exception as e:
            print(f" ❌ {e}")
            if attempt < 2:
                print("   等待 5s 重试 …")
                time.sleep(5)

    raise RuntimeError(f"生成失败：{filename}")


def main():
    if not API_KEY:
        print("❌ 未找到 AICODECAT_GEMINI_API_KEY")
        sys.exit(1)

    print(f"📡 API: {BASE_URL} / Model: {MODEL}")
    results = []
    for d in DIAGRAMS:
        path = generate_image(d["prompt"], d["filename"])
        results.append(path)

    print(f"\n✅ 全部完成，共 {len(results)} 张：")
    for p in results:
        print(f"   {p}")


if __name__ == "__main__":
    main()
