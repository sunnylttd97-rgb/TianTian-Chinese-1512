"""Giải đáp án phần nghe của đề nguyên văn: gửi file MP3 gốc cho Gemini để chép lời và chọn đáp án.

Chạy một lần:
    python tools/solve_listening.py        # mọi đề còn câu nghe chưa có đáp án
    python tools/solve_listening.py A1
Kết quả ghi lại vào tt/data/official/<đề>.json (lời thoại + đáp án). Chạy xong khởi động lại app.

Lưu ý: đáp án do AI xác định, nên tra lại vài câu khi có thời gian.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tt import ai  # noqa: E402  (nạp .env)

LET = "ABCD"


def ask(client, types, model, audio: bytes, task: str) -> dict:
    r = client.models.generate_content(
        model=model,
        contents=[types.Content(role="user", parts=[types.Part.from_bytes(data=audio, mime_type="audio/mpeg"), types.Part.from_text(text=task)])],
        config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
    )
    m = re.search(r"\{[\s\S]*\}", r.text or "")
    return json.loads(m.group(0) if m else r.text)


def main():
    from google import genai
    from google.genai import types

    key = os.getenv("GEMINI_API_KEY")
    if not key:
        sys.exit("Chưa có GEMINI_API_KEY. Hãy điền vào file .env")
    client = genai.Client(api_key=key)
    model = os.getenv("GEMINI_MODEL_SMART") or os.getenv("GEMINI_MODEL") or "gemini-flash-latest"
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for f in sorted((ROOT / "tt" / "data" / "official").glob("*.json")):
        if only and f.stem != only:
            continue
        T = json.loads(f.read_text("utf-8"))
        changed = 0
        for p in T.get("listening", {}).get("parts", []):
            num = p["from"]
            for it in p.get("items", []):
                if it.get("a", -1) >= 0 or not it.get("audio"):
                    num += 1
                    continue
                audio = (ROOT / "assets" / "audio" / it["audio"]).read_bytes()
                head = (
                    "This is one question from the listening section of the TOCFL (Taiwan Mandarin) Band A test. "
                    "Transcribe exactly what is said in Traditional Chinese (the recording may say the question twice; transcribe it once), then choose the correct answer. "
                )
                if p["type"] == "picq":
                    task = head + (
                        f"The test sheet shows ONE picture: {it['img']['prompt'].split('. Photorealistic')[0]}. "
                        "The recording asks a question and reads three answers (A)(B)(C). Choose the answer that matches the picture. "
                        'Return JSON {"lines":[["", "question"]],"options":["A text","B text","C text"],"answer":"A|B|C"}.'
                    )
                elif p["type"] == "dlgpic":
                    pics = "; ".join(f"({LET[k]}) {o['prompt'].split('. Photorealistic')[0]}" for k, o in enumerate(it["o_img"]))
                    task = head + (
                        f"The test sheet shows three pictures: {pics}. The recording is a short dialogue (and maybe a question). Choose the picture that answers it. "
                        'Return JSON {"lines":[["男|女|", "text"], ...],"answer":"A|B|C"}.'
                    )
                else:
                    opts = "; ".join(f"({LET[k]}) {o}" for k, o in enumerate(it["o"]))
                    task = head + (
                        f"The printed options are: {opts}. The recording is a dialogue followed by a question. "
                        'Return JSON {"lines":[["男|女|", "text"], ...],"answer":"A|B|C|D"}.'
                    )
                for attempt in range(3):
                    try:
                        j = ask(client, types, model, audio, task)
                        a = LET.index(str(j["answer"]).strip()[:1].upper())
                        it["a"] = a
                        it["script"] = [[str(x[0]), str(x[1])] for x in j.get("lines", []) if len(x) == 2]
                        if p["type"] == "picq" and j.get("options"):
                            it["o"] = [str(o) for o in j["options"]][:3]
                        changed += 1
                        print(f"{f.stem} câu {num}: {LET[a]}  {' / '.join(x[1] for x in it['script'])[:80]}")
                        break
                    except Exception as e:  # noqa: BLE001
                        print(f"{f.stem} câu {num}: lỗi {str(e)[:120]}, thử lại")
                        time.sleep(20 if "429" in str(e) else 4)
                num += 1
                f.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{f.stem}: đã giải {changed} câu nghe")
    print("Xong. Khởi động lại app: bash run.sh")


if __name__ == "__main__":
    main()
