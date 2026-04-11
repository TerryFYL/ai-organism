#!/usr/bin/env python3
"""Generate English versions of the two AI Organism diagrams."""
import os, sys, json, base64, time, requests
from pathlib import Path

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
API_KEY  = ENV.get("AICODECAT_GEMINI_API_KEY", "")
BASE_URL = ENV.get("AICODECAT_GEMINI_BASE_URL", "https://aicode.cat")
MODEL    = ENV.get("AICODECAT_GEMINI_IMAGE_MODEL", "gemini-3-pro-image-preview")
OUTPUT_DIR = Path(__file__).parent

STYLE_EN = (
    "Whiteboard hand-drawn style diagram, off-white textured background, "
    "thick dark-gray marker strokes with natural hand-drawn wobble, "
    "color palette: deep teal #1a6880 for main blocks, orange #e8820a for accents, "
    "hand-written font feel, like a medical professor sketching on a classroom whiteboard, "
    "uneven line weight, slight jitter — NOT clean vector style, "
    "must include: main elements + connecting arrows + corner decorative icons + "
    "orange wavy underline accents + small dot decorations, "
    "medium-high element density — do not leave large blank areas, "
    "ALL text labels in English only — no Chinese, no Japanese, "
    "16:9 landscape composition, "
)

DIAGRAMS_EN = [
    {
        "filename": "01_architecture_en.png",
        "prompt": (
            STYLE_EN +
            "Topic: Personal AI Organism — six biological systems architecture diagram. "
            "Center of the image: an organic oval outline representing the organism, "
            "divided into six labeled regions: "
            "① Skeleton System — top-left, labels: 'Rules / Skills / Projects', blue bone-line style. "
            "② Neural System — top-center, labels: 'Memory / Wiki / Association Graph', orange neural-network lines. "
            "③ Immune System — top-right, labels: 'Red Lines / Security Gate / Zero Fabrication', blue shield icon. "
            "④ Metabolism — bottom-left, labels: 'Assimilation / Compression / Degradation', circular arrows. "
            "⑤ Sensory System — bottom-center, labels: 'Email Nerve / Messaging / Signal Bus', antenna icon. "
            "⑥ Autonomic System — bottom-right, labels: 'Hippocampus @02:00 / Evolution Engine / Cron Jobs', moon + clock icon. "
            "Interconnecting arrows between systems to show information flow. "
            "Title at top: 'Personal AI Organism'. "
            "Corner decorations: small DNA helix top-left, small neuron bottom-right, orange wavy line at bottom."
        ),
    },
    {
        "filename": "02_flow_en.png",
        "prompt": (
            STYLE_EN +
            "Topic: Personal AI Organism — one day's data flow, timeline left to right. "
            "Three time blocks separated by vertical dividers: "
            "【Daytime ☀️】left: External signals (Email / Messaging / User Input) "
            "→ Sensory System (Signal Bus) → Immune Gate → Write to Memory Layer. "
            "【Evening 🌆】center: Metabolism activates — "
            "Assimilation → Compression Test → Degrade Redundancy, Association Graph update, circular arrows. "
            "【02:00 AM 🌙】right: Hippocampus Consolidation, six phases labeled: "
            "Activate / Score / Extract / Associate / Prune / Pre-activate, "
            "moon + brain icon, label 'LaunchAgent @02:00'. "
            "Short English labels for each stage, overall feeling of 'one day's organic metabolism'. "
            "Title at top: 'Personal AI Organism · Daily Data Flow'. "
            "Corner decorations: small alarm clock top-left, sleep wave (ZZZ) bottom-right, orange wavy line at top."
        ),
    },
]

def generate_image(prompt, filename):
    url = f"{BASE_URL}/v1beta/models/{MODEL}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": API_KEY}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["image", "text"]},
    }
    print(f"\n🎨 Generating: {filename}  (prompt {len(prompt)} chars)")
    for attempt in range(1, 3):
        try:
            print(f"   Attempt {attempt}/2 ...", end="", flush=True)
            resp = requests.post(url, headers=headers, json=payload, timeout=150)
            resp.raise_for_status()
            data = resp.json()
            for part in data["candidates"][0]["content"]["parts"]:
                if "inlineData" in part:
                    img_bytes = base64.b64decode(part["inlineData"]["data"])
                    out = OUTPUT_DIR / filename
                    out.write_bytes(img_bytes)
                    print(f" ✅ {len(img_bytes)//1024} KB → {out}")
                    return out
            print(f" ⚠️  no image data: {json.dumps(data)[:200]}")
        except Exception as e:
            print(f" ❌ {e}")
            if attempt < 2:
                print("   Retrying in 5s...")
                time.sleep(5)
    raise RuntimeError(f"Failed: {filename}")

def main():
    if not API_KEY:
        print("❌ AICODECAT_GEMINI_API_KEY not found"); sys.exit(1)
    print(f"📡 {BASE_URL} / {MODEL}")
    for d in DIAGRAMS_EN:
        generate_image(d["prompt"], d["filename"])
    print("\n✅ Done.")

if __name__ == "__main__":
    main()
