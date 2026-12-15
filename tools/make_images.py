"""Tạo ảnh minh họa như ảnh chụp cho đề thi bằng Gemini.

Chạy một lần (ảnh đã có thì bỏ qua):
    python tools/make_images.py            # mọi đề trong tt/data/official
    python tools/make_images.py A1         # chỉ đề A1
Ảnh lưu ở assets/exam_img/<id>.jpg. Chạy xong thì khởi động lại app (bash run.sh).

Cần GEMINI_API_KEY (trong .env hoặc biến môi trường).
Mô hình tạo ảnh đặt bằng GEMINI_IMAGE_MODEL (mặc định gemini-2.5-flash-image).
"""

from __future__ import annotations

import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tt import ai  # noqa: E402  (nạp .env)

OUT = ROOT / "assets" / "exam_img"
MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")


def prompts(test: dict):
    for sk in ("listening", "reading"):
        for p in test.get(sk, {}).get("parts", []):
            for it in p.get("items", []):
                if it.get("img"):
                    yield it["img"]
                for o in it.get("o_img") or []:
                    yield o


def main():
    from google import genai
    from google.genai import types
    from PIL import Image

    key = os.getenv("GEMINI_API_KEY")
    if not key:
        sys.exit("Chưa có GEMINI_API_KEY. Hãy điền vào file .env")
    client = genai.Client(api_key=key)
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1] if len(sys.argv) > 1 else None
    files = sorted((ROOT / "tt" / "data" / "official").glob("*.json"))
    todo = []
    for f in files:
        if only and f.stem != only:
            continue
        todo += [x for x in prompts(json.loads(f.read_text("utf-8"))) if not (OUT / f"{x['id']}.jpg").exists()]
    print(f"Cần tạo {len(todo)} ảnh bằng {MODEL}")
    for i, x in enumerate(todo, 1):
        for attempt in range(3):
            try:
                r = client.models.generate_content(
                    model=MODEL,
                    contents=x["prompt"] + " Square 1:1 image.",
                    config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
                )
                data = next(p.inline_data.data for p in r.candidates[0].content.parts if getattr(p, "inline_data", None))
                im = Image.open(io.BytesIO(data)).convert("RGB")
                im.thumbnail((768, 768))
                im.save(OUT / f"{x['id']}.jpg", quality=84)
                print(f"[{i}/{len(todo)}] {x['id']} ✓")
                break
            except Exception as e:  # noqa: BLE001
                msg = str(e)
                wait = 30 if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) else 5
                print(f"[{i}/{len(todo)}] {x['id']} lỗi ({msg[:120]}), thử lại sau {wait}s")
                time.sleep(wait)
    print("Xong. Khởi động lại app để thấy ảnh: bash run.sh")


if __name__ == "__main__":
    main()
