"""Gọi Google Gemini từ máy chủ Python. Khóa chỉ đọc từ biến môi trường, không bao giờ gửi xuống trình duyệt."""

from __future__ import annotations

import datetime as _dt
import json
import os
import asyncio
import re
from pathlib import Path

# Đọc file .env ở thư mục gốc dự án (nếu có) để lấy GEMINI_API_KEY khi chạy trên máy.
_env = Path(__file__).resolve().parent.parent / ".env"
if _env.exists():
    for _line in _env.read_text("utf-8").splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

# Mặc định dùng Gemini Developer API (khóa AI Studio, dạng AIza... hoặc AQ....). Đặt GOOGLE_GENAI_USE_VERTEXAI=1 nếu dùng Vertex AI.
VERTEX = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in ("1", "true")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash" if VERTEX else "gemini-flash-latest")
MODEL_SMART = os.getenv("GEMINI_MODEL_SMART", MODEL)
DAILY_LIMIT = int(os.getenv("AI_DAILY_LIMIT", "80"))
GLOBAL_LIMIT = int(os.getenv("AI_GLOBAL_LIMIT", "5000"))  # tổng lượt AI mỗi ngày cho cả máy chủ, để bảo vệ ngân sách

LANG_NAME = {"vi": "Vietnamese", "en": "English", "id": "Indonesian", "th": "Thai", "fil": "Filipino"}
LEVEL_CEFR = ["Novice (Pre-A1)", "A1", "A2", "B1", "B2", "C1", "C2"]


class AIError(Exception):
    """code: no_key | limit | busy | failed | parse"""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail


_client = None
_usage: dict[tuple[str, str], int] = {}


# AI dự phòng theo chuẩn OpenAI (chat/completions). Mặc định dùng Groq (miễn phí, không cần thẻ).
# Đặt AI_PROVIDER=groq và GROQ_API_KEY. Có thể dùng nhà cung cấp khác bằng OPENAI_COMPAT_URL/KEY/MODEL.
# (GitHub Models đã ngừng hoạt động từ 30/07/2026 nên không dùng nữa.)
PROVIDER = os.getenv("AI_PROVIDER", "").lower()  # "gemini", "groq", "openai" hoặc để trống (tự chọn)
_OAI = {
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b",
             "meta-llama/llama-4-scout-17b-16e-instruct"),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY", "gpt-4.1-mini", "gpt-4.1-mini"),
}
_auto = next((k for k in ("groq", "openai") if os.getenv(_OAI[k][1])), "groq")
_url, _keyname, _model, _vmodel = _OAI.get(PROVIDER, _OAI[_auto])
GH_URL = os.getenv("OPENAI_COMPAT_URL", _url)
GH_TOKEN = os.getenv("OPENAI_COMPAT_KEY") or os.getenv(_keyname) or ""
GH_MODEL = os.getenv("OPENAI_COMPAT_MODEL") or os.getenv("GROQ_MODEL") or _model
GH_VISION_MODEL = os.getenv("OPENAI_COMPAT_VISION_MODEL") or _vmodel
# Ghi ra log khi khởi động để biết app đang dùng AI nào (không in khóa).
print(f"[tt.ai] provider={PROVIDER or 'auto'} gemini_key={'yes' if os.getenv('GEMINI_API_KEY') else 'no'} "
      f"fallback_key={'yes' if GH_TOKEN else 'no'} url={GH_URL} model={GH_MODEL}", flush=True)


_picked_model: str | None = None
_ranked: list[str] = []
# Gói Gemini miễn phí chỉ cho vài lượt gọi mỗi phút: gọi tối đa 3 lượt cùng lúc để không bị từ chối (429).
_gate: asyncio.Semaphore | None = None


def _sem() -> asyncio.Semaphore:
    global _gate
    if _gate is None:
        _gate = asyncio.Semaphore(int(os.getenv("AI_CONCURRENCY", "3")))
    return _gate


_cool_until = 0.0  # khi mọi model đều hết lượt: tạm nghỉ, không gọi tiếp cho đỡ tốn lượt miễn phí


_RETRY_CODES = ("404", "NOT_FOUND", "503", "UNAVAILABLE", "overloaded", "429", "RESOURCE_EXHAUSTED", "quota")


def _pick_model(client) -> str | None:
    """Hỏi Google danh sách model mà khóa này dùng được, chọn bản Flash mới nhất."""
    global _picked_model
    if _picked_model:
        return _picked_model
    names = []
    try:
        for m in client.models.list():
            acts = getattr(m, "supported_actions", None) or []
            n = (m.name or "").split("/")[-1]
            if "generateContent" in acts or not acts:
                names.append(n)
    except Exception as e:  # noqa: BLE001
        print(f"[tt.ai] could not list Gemini models: {str(e)[:200]}", flush=True)
        return None
    print(f"[tt.ai] Gemini models for this key: {', '.join(names[:40])}", flush=True)

    def score(n: str):
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", n)]
        bad = any(w in n for w in ("lite", "preview", "exp", "image", "tts", "audio", "live", "embedding", "thinking"))
        return (not bad, nums[0] if nums else 0, -len(n))

    flash = [n for n in names if "flash" in n and not any(w in n for w in ("image", "tts", "audio", "live", "embedding"))]
    pool = flash or [n for n in names if "gemini" in n and "embedding" not in n]
    if not pool:
        return None
    _ranked[:] = sorted(pool, key=score, reverse=True)
    _picked_model = _ranked[0]
    print(f"[tt.ai] Gemini models to try: {', '.join(_ranked[:6])}", flush=True)
    return _picked_model


def available() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("TT_AI_MOCK") or GH_TOKEN)


def _gh_call(msgs: list[dict], images, json_mode: bool, temperature: float) -> str:
    import base64
    import urllib.error
    import urllib.request

    out = []
    for i, m in enumerate(msgs):
        role = "assistant" if m["role"] == "assistant" else "user"
        if images and i == len(msgs) - 1:
            parts = [{"type": "image_url", "image_url": {"url": f"data:{mt};base64,{base64.b64encode(b).decode()}"}} for b, mt in images]
            out.append({"role": role, "content": parts + [{"type": "text", "text": m["content"]}]})
        else:
            out.append({"role": role, "content": m["content"]})
    body = {"model": GH_VISION_MODEL if images else GH_MODEL, "messages": out, "temperature": temperature}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(GH_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {GH_TOKEN}", "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "tiantian-chinese"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw, code, ctype = r.read().decode(errors="replace"), r.status, r.headers.get("Content-Type", "")
        try:
            d = json.loads(raw)
        except ValueError as e:
            if code == 200 and raw.strip() and "html" not in ctype:  # có nơi trả thẳng câu trả lời dạng văn bản
                print(f"[tt.ai] AI plain-text answer ({ctype}): {raw[:120]!r}", flush=True)
                return raw.strip()
            msg = f"HTTP {code} {ctype}: {raw[:300]!r}"
            print(f"[tt.ai] AI error ({GH_MODEL}): {msg}", flush=True)
            raise AIError("failed", msg) from e
    except urllib.error.HTTPError as e:
        msg = f"{e.code} {e.read().decode(errors='replace')[:300]}"
        print(f"[tt.ai] AI error ({GH_MODEL}): {msg}", flush=True)
        raise AIError("busy" if e.code == 429 else "failed", msg) from e
    except Exception as e:  # noqa: BLE001
        print(f"[tt.ai] AI error ({GH_MODEL}): {e}", flush=True)
        raise AIError("failed", str(e)[:300]) from e
    if not isinstance(d, dict) or "choices" not in d:
        return raw.strip()  # câu trả lời JSON của model được trả thẳng, không bọc trong "choices"
    text = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    if not text.strip():
        raise AIError("failed", "empty answer")
    return text.strip()


async def _gh_generate(msgs, images, json_mode, temperature) -> str:
    if not GH_TOKEN:
        print("[tt.ai] no AI key (set GROQ_API_KEY or GEMINI_API_KEY)", flush=True)
        raise AIError("no_key")
    return await asyncio.to_thread(_gh_call, msgs, images, json_mode, temperature)


def _get_client():
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise AIError("no_key")
        from google import genai

        _client = genai.Client(vertexai=True, api_key=key) if VERTEX else genai.Client(api_key=key)
    return _client


def bump(user: str) -> None:
    """Giới hạn số lượt AI mỗi người mỗi ngày (đếm trong bộ nhớ máy chủ)."""
    if (user or "").startswith("tool:"):
        return  # công cụ chạy tay (dịch hàng loạt, tạo ảnh) không tính vào hạn mức
    day = _dt.date.today().isoformat()
    g = ("*", day)
    if _usage.get(g, 0) >= GLOBAL_LIMIT:
        raise AIError("busy")
    k = (user or "anon", day)
    n = _usage.get(k, 0) + 1
    if n > DAILY_LIMIT:
        raise AIError("limit")
    _usage[k] = n
    _usage[g] = _usage.get(g, 0) + 1
    if len(_usage) > 50000:  # dọn các ngày cũ
        for key in [key for key in _usage if key[1] != day]:
            _usage.pop(key, None)


async def generate(
    prompt: str | list[dict],
    *,
    user: str = "",
    images: list[tuple[bytes, str]] | None = None,
    smart: bool = False,
    json_mode: bool = False,
    temperature: float = 0.6,
) -> str:
    if os.getenv("TT_AI_MOCK"):  # chỉ dùng khi kiểm thử giao diện, không cần khóa
        return _mock(prompt if isinstance(prompt, str) else prompt[-1]["content"])
    bump(user)
    msgs = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
    if PROVIDER in ("groq", "openai", "github") or (not os.getenv("GEMINI_API_KEY") and GH_TOKEN):
        return await _gh_generate(msgs, images, json_mode, temperature)
    from google.genai import types

    client = _get_client()
    contents = []
    for i, m in enumerate(msgs):
        parts = []
        if images and i == len(msgs) - 1:
            parts += [types.Part.from_bytes(data=b, mime_type=mt) for b, mt in images]
        parts.append(types.Part.from_text(text=m["content"]))
        contents.append(types.Content(role="model" if m["role"] == "assistant" else "user", parts=parts))
    cfg = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )
    global _picked_model, _cool_until
    import time as _time
    if _time.time() < _cool_until:
        raise AIError("busy", "cooling down")
    model = _picked_model or (MODEL_SMART if smart else MODEL)
    try:
        async with _sem():
            model = _picked_model or model  # lượt chờ phía sau dùng luôn model đã chạy được
            r = None
            last: Exception | None = None
            for attempt in range(2):
                try:
                    r = await client.aio.models.generate_content(model=model, contents=contents, config=cfg)
                    break
                except Exception as e:  # noqa: BLE001
                    # Model không có với khóa này (404), quá tải (503) hay hết lượt (429): thử lần lượt các model khác.
                    m0 = str(e)
                    if not any(c in m0 for c in _RETRY_CODES):
                        raise
                    last = e
                    print(f"[tt.ai] Gemini model {model} failed: {m0[:160]}", flush=True)
                    if not _ranked:
                        await asyncio.to_thread(_pick_model, client)
                    for alt in [x for x in _ranked if x != model][:5]:
                        try:
                            r = await client.aio.models.generate_content(model=alt, contents=contents, config=cfg)
                            _picked_model = model = alt
                            print(f"[tt.ai] using Gemini model {alt}", flush=True)
                            break
                        except Exception as e2:  # noqa: BLE001
                            last = e2
                            print(f"[tt.ai] Gemini model {alt} failed: {str(e2)[:160]}", flush=True)
                    if r is not None:
                        break
                    if attempt == 0:  # mọi model đều bận: đợi một chút rồi thử lại một lần
                        await asyncio.sleep(float(os.getenv("AI_RETRY_WAIT", "12")))
            if r is None:
                raise last or AIError("failed")
    except AIError:
        raise
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        print(f"[tt.ai] Gemini error ({model}): {msg[:400]}", flush=True)
        if GH_TOKEN and PROVIDER != "gemini" and ("401" in msg or "403" in msg or "UNAUTHENTICATED" in msg or "API_KEY" in msg):
            print("[tt.ai] Gemini key rejected, using the fallback AI instead", flush=True)
            return await _gh_generate(msgs, images, json_mode, temperature)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg or "UNAVAILABLE" in msg:
            _cool_until = _time.time() + float(os.getenv("AI_COOLDOWN", "120"))
            print("[tt.ai] all Gemini models busy or out of free quota; pausing AI calls for a while", flush=True)
            raise AIError("busy", msg[:200]) from e
        raise AIError("failed", msg[:300]) from e
    text = (r.text or "").strip()
    if not text:
        raise AIError("failed", "empty answer")
    return text


async def generate_json(prompt: str | list[dict], **kw) -> dict:
    text = await generate(prompt, json_mode=True, **kw)
    m = re.search(r"\{[\s\S]*\}", text)
    try:
        return json.loads(m.group(0) if m else text)
    except Exception as e:  # noqa: BLE001
        print(f"[tt.ai] could not read JSON from the AI answer: {text[:200]!r}", flush=True)
        raise AIError("parse", text[:200]) from e


def _mock(p: str) -> str:
    if "study coach" in p:
        return "Hôm nay hãy ôn 12 từ cũ trước rồi học 20 từ mới. Chú ý từ 歡迎, bạn hay chọn nhầm nghĩa."
    if "into natural Traditional Chinese" in p:
        return json.dumps({"zh": "我想買一張去臺南的火車票。", "pinyin": "wǒ xiǎng mǎi yì zhāng qù Táinán de huǒchē piào."}, ensure_ascii=False)
    if "Read all the Chinese text" in p:
        return json.dumps({"text": "珍珠奶茶 大杯 六十元", "translation": "Trà sữa trân châu, ly lớn, 60 đài tệ"}, ensure_ascii=False)
    if "Translate this" in p:
        return "Tôi học tiếng Trung ở Đài Loan, thấy rất thú vị. Cuối tuần tôi thường cùng bạn bè đi chợ đêm ăn uống."
    if "study planner" in p:
        return json.dumps({"summary": "Một tuần cân bằng ôn và học mới.", "days": [{"day": f"Ngày {i}", "focus": "Ôn từ yếu", "tasks": ["Ôn 15 từ", "Nghe hội thoại 10 phút"]} for i in range(1, 8)]}, ensure_ascii=False)
    if "天天老師" in p:
        return json.dumps({"zh": "你好！你是哪國人？", "pinyin": "nǐ hǎo! nǐ shì nǎ guó rén?", "translation": "Chào bạn! Bạn là người nước nào?", "correction": ""}, ensure_ascii=False)
    if "pronunciation coach" in p:
        return json.dumps({"pinyin": "wǒ xiǎng qù yèshì", "issues": [{"char": "想", "expected": "xiǎng", "likely": "xiàng", "tip": "Thanh 3: hạ giọng rồi lên."}], "overall": "Khá tốt, chú ý thanh 3."}, ensure_ascii=False)
    if "short, interesting story" in p:
        return json.dumps({"title": "夜市", "sentences": [{"zh": "我和朋友去夜市。", "pinyin": "wǒ hé péngyǒu qù yèshì.", "tr": "Tôi và bạn đi chợ đêm."}], "new": [{"w": "攤位", "pinyin": "tānwèi", "mean": "sạp hàng"}], "questions": [{"q": "Họ đi đâu?", "options": ["Chợ đêm", "Trường", "Ngân hàng", "Bệnh viện"], "answer": 0}]}, ensure_ascii=False)
    if "Role-play" in p:
        return json.dumps({"zh": "歡迎光臨！要吃什麼？", "pinyin": "huānyíng guānglín! yào chī shénme?", "translation": "Xin mời! Bạn muốn ăn gì?"}, ensure_ascii=False)
    if "TOCFL Writing examiner" in p:
        return json.dumps({"scores": {"task": 4, "vocabulary": 3, "grammar": 3, "coherence": 4}, "level": "A2", "summary": "Bài viết rõ ý.", "corrected": "我家有四個人。", "fixes": [{"wrong": "我家有四人", "right": "我家有四個人", "why": "Thiếu lượng từ 個."}]}, ensure_ascii=False)
    return json.dumps({"summary": "Đây là menu quán trà sữa.", "lines": [{"zh": "珍珠奶茶", "pinyin": "zhēnzhū nǎichá", "tr": "trà sữa trân châu"}], "words": [{"w": "奶茶", "pinyin": "nǎichá", "mean": "trà sữa"}],
                       "recognized": "好", "correct": True, "score": 82, "feedback": "Chữ cân đối.", "strokes": "Viết bộ 女 trước.", "score_x": 0}, ensure_ascii=False)
