"""Dịch hàng loạt bằng Gemini những nội dung còn thiếu bản dịch.

Cách chạy (trong thư mục dự án, đã có GEMINI_API_KEY trong .env):

    python tools/translate.py vi            # nghĩa tiếng Việt cho từ và câu ví dụ còn thiếu
    python tools/translate.py id th fil     # nghĩa từ, câu ví dụ và nội dung bài học cho Indonesia, Thái, Philippines
    python tools/translate.py id --only lessons   # chỉ dịch bài học
    python tools/translate.py vi --limit 500      # dịch thử 500 mục trước

Chạy lại bao nhiêu lần cũng được: chỉ dịch phần còn thiếu, lưu sau mỗi lô nên dừng giữa chừng không mất gì.
Bản dịch tiếng Việt ghi thẳng vào tt/data/words.json; các ngôn ngữ khác ghi vào tt/data/loc_<lang>.json
và các khóa <lang> trong tt/data/lessons.json.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import pathlib
import sys

R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))

from tt import ai  # noqa: E402

D = R / "tt" / "data"
NAME = {"vi": "Vietnamese", "id": "Indonesian", "th": "Thai", "fil": "Filipino (Tagalog)"}
BATCH = 60


def load(p: pathlib.Path, default):
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def save(p: pathlib.Path, obj) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "utf-8")
    tmp.replace(p)


async def ask(items: list[dict], lang: str, kind: str) -> dict[str, str]:
    """items: [{k, zh, en, (py)}] -> {k: bản dịch}"""
    if kind == "word":
        task = (
            f"Give the {NAME[lang]} meaning of each Traditional Chinese (Taiwan) word for a learner's dictionary. "
            "Use the English gloss only as a hint. Keep it short: 1-4 common equivalents separated by '; ', no explanations, "
            "no pinyin, no classifiers list. For particles or grammar words, give a short description in brackets."
        )
    else:
        task = f"Translate each Traditional Chinese (Taiwan Mandarin) text into natural, accurate {NAME[lang]} for a language learner. Use the English only as a hint."
    prompt = task + '\nReturn only JSON: {"k": "translation", ...} using the same keys.\n\n' + json.dumps({x["k"]: {"zh": x["zh"], "en": x.get("en", "")} for x in items}, ensure_ascii=False)
    for attempt in range(4):
        try:
            j = await ai.generate_json(prompt, user="tool:translate", temperature=0.2)
            return {str(k): str(v).strip() for k, v in j.items() if isinstance(v, (str, int, float)) and str(v).strip()}
        except ai.AIError as e:
            if e.code in ("no_key",):
                raise
            await asyncio.sleep(5 * (attempt + 1))
    return {}


async def run_words(lang: str, limit: int) -> None:
    p = D / "words.json"
    W = load(p, [])
    loc_p = D / f"loc_{lang}.json"
    loc = load(loc_p, {"w": {}, "ex": {}})
    # thứ tự: từ trong bài học trước, rồi theo cấp từ thấp đến cao
    lesson_ids = []
    for x in load(D / "lessons.json", {}).get("lessons", []):
        lesson_ids += x.get("words", []) + x.get("extra", [])
    order = {i: n for n, i in enumerate(dict.fromkeys(lesson_ids))}
    W_sorted = sorted(W, key=lambda w: (order.get(w[0], 10**6), w[6] if w[6] is not None else 9, w[0]))

    def need_w(w):
        if not (w[4] or w[5]):
            return False
        return not w[5] if lang == "vi" else str(w[0]) not in loc["w"]

    def need_x(w):
        if not w[7]:
            return False
        return not w[9] if lang == "vi" else str(w[0]) not in loc["ex"]

    for kind, need in (("word", need_w), ("ex", need_x)):
        todo = [w for w in W_sorted if need(w)][: limit or None]
        print(f"[{lang}] {kind}: {len(todo)} cần dịch")
        for s in range(0, len(todo), BATCH):
            chunk = todo[s : s + BATCH]
            items = [{"k": str(w[0]), "zh": w[1] if kind == "word" else w[7], "en": w[4] if kind == "word" else w[8]} for w in chunk]
            got = await ask(items, lang, kind)
            for w in chunk:
                v = got.get(str(w[0]))
                if not v:
                    continue
                if lang == "vi":
                    w[5 if kind == "word" else 9] = v
                else:
                    loc["w" if kind == "word" else "ex"][str(w[0])] = v
            save(p, W) if lang == "vi" else save(loc_p, loc)
            print(f"  {min(s + BATCH, len(todo))}/{len(todo)}")


async def run_lessons(lang: str) -> None:
    if lang == "vi":
        return
    p = D / "lessons.json"
    L = load(p, {})
    for lid, x in enumerate(L.get("lessons", [])):
        items = []
        refs = []
        def add(obj, key_zh="zh", fallback="en"):
            if obj and not obj.get(lang) and (obj.get(key_zh) or obj.get(fallback)):
                refs.append(obj)
                items.append({"k": str(len(items)), "zh": obj.get(key_zh) or "", "en": obj.get(fallback) or ""})
        add(x.get("title"))
        add(x.get("goal"), key_zh="en")
        for d in x.get("dialogue") or []:
            add(d)
        for d in x.get("reading") or []:
            add(d)
        for g in x.get("grammar") or []:
            if not g.get(lang):
                refs.append(g)
                items.append({"k": str(len(items)), "zh": g.get("p", ""), "en": g.get("en", "")})
            for e in g.get("ex") or []:
                add(e)
        if not items:
            continue
        got = await ask(items, lang, "text")
        for n, obj in enumerate(refs):
            v = got.get(str(n))
            if v:
                obj[lang] = v
        save(p, L)
        print(f"[{lang}] bài {x['id']}: {len(got)}/{len(items)}")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("langs", nargs="+", choices=list(NAME))
    ap.add_argument("--only", choices=["words", "lessons"])
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("TT_AI_MOCK")):
        sys.exit("Chưa có GEMINI_API_KEY trong .env")
    for lang in a.langs:
        if a.only != "lessons":
            await run_words(lang, a.limit)
        if a.only != "words":
            await run_lessons(lang)


if __name__ == "__main__":
    asyncio.run(main())
