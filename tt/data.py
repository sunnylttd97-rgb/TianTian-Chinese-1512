"""天天華語 · dữ liệu: từ vựng, bài học, từ điển mở rộng, đề thi."""

from __future__ import annotations

import json
import random
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

D = Path(__file__).parent / "data"

# words.json: [id, w, py, pos, en, vi, lv, ex_zh, ex_en, ex_vi, hv, tbcl, zy]
WORDS: list[list] = json.loads((D / "words.json").read_text("utf-8"))
BY_ID: dict[int, list] = {w[0]: w for w in WORDS}
_L = json.loads((D / "lessons.json").read_text("utf-8"))
LEVELS: dict[str, dict] = _L["levels"]
LESSONS: list[dict] = _L["lessons"]
LESSON_BY_ID = {x["id"]: x for x in LESSONS}
ICONS: dict[str, str] = json.loads((D / "icons.json").read_text("utf-8"))
EXAM_A1: dict = json.loads((D / "exam_a1.json").read_text("utf-8"))
# dict_ext.json: [trad, simp, py, en]
EXT: list[list] = json.loads((D / "dict_ext.json").read_text("utf-8"))

LEVEL_COLORS = [  # (đậm, nhạt) — bảng màu truyền thống
    ("#6E7DCA", "#E4E8FA"),  # 0 紫 tím
    ("#4E89B5", "#DDEAF4"),  # 1 天青 xanh trời
    ("#B07A22", "#F4E6CC"),  # 2 琥珀 hổ phách
    ("#3E7A5E", "#DCEBE2"),  # 3 翡翠 phỉ thúy
    ("#2E6E7E", "#D7E8EC"),  # 4 青 xanh
    ("#3D4985", "#DDE1F2"),  # 5 黛 lam
    ("#6B3F5A", "#E8DCE3"),  # 6 紫檀 tử đàn
]
LEVEL_SEAL = ["準", "入", "基", "進", "高", "流", "精"]


def form(w: list) -> str:
    return re.split(r"[／/]", w[1])[0]


# Nghĩa và bản dịch câu cho ngôn ngữ khác (id, th, fil): tt/data/loc_<lang>.json = {"w": {id: nghĩa}, "ex": {id: dịch câu}}
LOC: dict[str, dict[str, dict[str, str]]] = {}
for _p in D.glob("loc_*.json"):
    LOC[_p.stem[4:]] = json.loads(_p.read_text("utf-8"))


def mean(w: list, lang: str) -> str:
    if lang == "vi":
        return w[5] or w[4]
    if lang in LOC:
        return LOC[lang].get("w", {}).get(str(w[0])) or w[4] or w[5]
    return w[4] or w[5]


def ex_tr(w: list, lang: str) -> str:
    if lang == "vi":
        return w[9] or w[8] or ""
    if lang in LOC:
        return LOC[lang].get("ex", {}).get(str(w[0])) or w[8] or ""
    return w[8] or ""


def has_mean(w: list) -> bool:
    return bool(w[4] or w[5])


def lessons_of(lv: int) -> list[dict]:
    return [x for x in LESSONS if int(x["level"]) == lv]


@lru_cache(maxsize=None)
def level_count(lv: int) -> int:
    return sum(1 for w in WORDS if w[6] == lv and has_mean(w))


def level_cum(lv: int) -> int:
    return sum(level_count(i) for i in range(lv + 1))


@lru_cache(maxsize=None)
def pool(lv: int) -> tuple[int, ...]:
    """Toàn bộ từ của một cấp, theo thứ tự bài học trước, rồi theo danh sách TBCL."""
    seen: set[int] = set()
    out: list[int] = []
    for x in lessons_of(lv):
        for i in x["words"]:
            w = BY_ID.get(i)
            if w and w[6] == lv and has_mean(w) and i not in seen:
                seen.add(i)
                out.append(i)
    rest = [w for w in WORDS if w[6] == lv and has_mean(w) and w[0] not in seen]
    rest.sort(key=lambda w: (w[11] or "9", w[0]))
    out += [w[0] for w in rest]
    return tuple(out)


# ---------- tra từ ----------
HAN = re.compile(r"[㐀-鿿]")


def is_han(s: str) -> bool:
    return bool(HAN.search(s))


def strip_py(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = re.sub(r"[̀-ͯ]", "", s).replace("ü", "u")
    return re.sub(r"[\s']+", "", s).lower()


def strip_vi(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = re.sub(r"[̀-ͯ]", "", s).replace("đ", "d").replace("Đ", "d")
    return re.sub(r"\s+", " ", s).strip().lower()


FI: dict[str, tuple[str, list]] = {}
for _w in WORDS:
    for _f in re.split(r"[／/]", _w[1]):
        _f = re.sub(r"[()（）]", "", _f)
        if _f and _f not in FI:
            FI[_f] = ("c", _w)
for _e in EXT:
    if _e[0] not in FI:
        FI[_e[0]] = ("x", _e)
T2S: dict[str, str] = {}
for _e in EXT:
    if _e[1] and len(_e[1]) == len(_e[0]):
        for _a, _b in zip(_e[0], _e[1]):
            if _a != _b and _a not in T2S:
                T2S[_a] = _b
MAXL = 8
# Địa danh hay gặp ở Đài Loan: ưu tiên giữ nguyên khi tách từ (tránh 去臺｜南 thay vì 去｜臺南)
PLACES = {p for base in ("臺北", "臺中", "臺南", "臺東", "臺灣", "新北", "高雄", "桃園", "新竹", "花蓮", "宜蘭", "基隆", "嘉義", "屏東", "苗栗", "彰化", "南投", "雲林", "澎湖", "金門", "中壢", "淡水", "九份", "墾丁", "日月潭", "阿里山", "西門町", "士林", "信義區", "板橋")
          for p in (base, base.replace("臺", "台"))}


def segment(txt: str) -> list[tuple[str, tuple[str, list] | None]]:
    """Tách câu bằng quy hoạch động: ít đoạn nhất, ưu tiên từ trong bộ từ vựng chính."""
    out: list[list] = []
    i, n0 = 0, len(txt)
    while i < n0:
        if not is_han(txt[i]):
            if out and out[-1][1] is None and not is_han(out[-1][0]):
                out[-1][0] += txt[i]
            else:
                out.append([txt[i], None])
            i += 1
            continue
        j = i
        while j < n0 and is_han(txt[j]):
            j += 1
        run, n = txt[i:j], j - i
        cost = [1e9] * (n + 1)
        prev = [-1] * (n + 1)
        val: list = [None] * (n + 1)
        cost[0] = 0
        for k in range(n):
            if cost[k] >= 1e9:
                continue
            for m in range(1, min(MAXL, n - k) + 1):
                p = run[k : k + m]
                v = FI.get(p)
                c = 0.9 if p in PLACES and v else ((1 if v[0] == "c" else 1.5) if v else (3 if m == 1 else 1e9))
                if c >= 1e9:
                    continue
                if cost[k] + c < cost[k + m]:
                    cost[k + m] = cost[k] + c
                    prev[k + m] = k
                    val[k + m] = v
        segs = []
        k = n
        while k > 0:
            segs.insert(0, [run[prev[k] : k], val[k]])
            k = prev[k]
        out += segs
        i = j
    return [(a, b) for a, b in out]


def simp(s: str) -> str:
    return "".join(T2S.get(c, c) for c in s)


def word_row(w: list, lang: str) -> dict[str, str]:
    lv = w[6]
    return {
        "id": str(w[0]),
        "w": w[1],
        "f": form(w),
        "py": w[2],
        "pos": w[3] or "",
        "m": mean(w, lang) or "",
        "hv": (w[10] or "") if lang == "vi" else "",
        "zy": w[12] or "",
        "ex": w[7] or "",
        "ext": ex_tr(w, lang),
        "lv": LEVELS[str(lv)]["cefr"] if str(lv) in LEVELS else "",
        "c": LEVEL_COLORS[lv][0] if 0 <= lv < 7 else "#6b6b6b",
        "s": simp(form(w)),
        "src": "core",
    }


def ext_row(e: list) -> dict[str, str]:
    return {"id": "", "w": e[0], "f": e[0], "py": e[2], "pos": "", "m": e[3], "hv": "", "zy": "", "ex": "", "ext": "",
            "lv": "CEDICT", "c": "#8a7a68", "s": e[1] or e[0], "src": "ext"}


def search(q: str, lang: str, limit: int = 40) -> list[dict[str, str]]:
    q = q.strip()
    if not q:
        return []
    if is_han(q):
        out, seen = [], set()
        hit = FI.get(q)
        if hit:
            out.append(word_row(hit[1], lang) if hit[0] == "c" else ext_row(hit[1]))
            seen.add(q)
        for w in WORDS:
            if len(out) >= limit:
                break
            f = form(w)
            if q in w[1] and f not in seen:
                seen.add(f)
                out.append(word_row(w, lang))
        return out
    sp, sv = strip_py(q), strip_vi(q)
    scored = []
    for w in WORDS:
        py = strip_py(w[2])
        m = strip_vi(mean(w, lang) or "")
        hv = strip_vi(w[10] or "")
        s = 0
        if py == sp:
            s = 90
        elif py.startswith(sp) and len(sp) >= 2:
            s = 60
        if sv and (m == sv or re.search(r"(^|[ ,;(])" + re.escape(sv) + r"($|[ ,;)])", m)):
            s = max(s, 100 if m == sv else 80)
        elif len(sv) >= 3 and sv in m:
            s = max(s, 40)
        if hv and sv == hv:
            s = max(s, 70)
        if s:
            scored.append((-s, w[6], w[0], w))
    scored.sort(key=lambda t: t[:3])
    return [word_row(t[3], lang) for t in scored[:limit]]


def analyze(txt: str, lang: str) -> list[dict[str, str]]:
    rows = []
    for t, v in segment(txt):
        if v is None:
            rows.append({"t": t, "py": "", "m": "", "s": "", "known": "0", "c": ""})
        elif v[0] == "c":
            w = v[1]
            rows.append({"t": t, "py": w[2].split("/")[0], "m": mean(w, lang) or "", "s": simp(t), "known": "1", "c": LEVEL_COLORS[w[6]][0] if 0 <= w[6] < 7 else ""})
        else:
            e = v[1]
            rows.append({"t": t, "py": e[2], "m": e[3], "s": e[1] or t, "known": "1", "c": "#8a7a68"})
    return rows


# ---------- câu hỏi luyện tập ----------
TONES = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def tone_variants(py: str) -> list[str]:
    out: set[str] = set()
    ch = list(py)
    for i, c in enumerate(ch):
        for v in TONES.values():
            k = v.find(c)
            if k >= 0:
                for t in range(4):
                    if t != k:
                        cc = ch.copy()
                        cc[i] = v[t]
                        out.add("".join(cc))
    lst = list(out)
    random.shuffle(lst)
    return lst[:3]


def distract(w: list, lv: int, n: int, key, lang: str | None = None) -> list[list]:
    """Phương án nhiễu cùng cấp. Ở giao diện tiếng Việt, nếu từ đích có nghĩa Việt
    thì chỉ lấy phương án cũng có nghĩa Việt, tránh lẫn tiếng Anh vào đáp án."""
    P = list(pool(lv))
    random.shuffle(P)
    seen, out = {key(w)}, []
    need_vi = lang == "vi" and bool(w[5])
    for i in P[:240]:
        o = BY_ID.get(i)
        if not o or o is w or (need_vi and not o[5]):
            continue
        k = key(o)
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(o)
        if len(out) >= n:
            break
    return out


def shuffled(a: list) -> list:
    a = list(a)
    random.shuffle(a)
    return a


def make_q(wid: int, typ: str, lv: int, lang: str) -> dict:
    w = BY_ID[wid]
    f, py = form(w), w[2].split("/")[0]
    if typ == "tone":
        v = tone_variants(py)
        if len(v) < 3:
            typ = "mean"
        else:
            return {"id": wid, "type": "tone", "prompt": f, "opts": shuffled([py, *v]), "ans": py}
    if typ == "cloze":
        if w[7] and f in w[7] and len(w[7]) <= 40:
            d = [form(o) for o in distract(w, lv, 3, form)]
            if len(d) == 3:
                return {"id": wid, "type": "cloze", "prompt": w[7].replace(f, "＿＿", 1), "opts": shuffled([f, *d]), "ans": f}
        typ = "rev"
    if typ in ("listen", "rev"):
        d = [form(o) for o in distract(w, lv, 3, form)]
        return {"id": wid, "type": typ, "prompt": mean(w, lang) if typ == "rev" else f, "opts": shuffled([f, *d]), "ans": f}
    d = [mean(o, lang) for o in distract(w, lv, 3, lambda o: mean(o, lang), lang)]
    return {"id": wid, "type": "mean", "prompt": f, "opts": shuffled([mean(w, lang), *d]), "ans": mean(w, lang)}


def example_sentences(lv: int, lang: str, n: int = 6) -> list[dict[str, str]]:
    out = []
    for i in pool(lv):
        w = BY_ID[i]
        if w[7] and len(w[7]) <= 22 and not re.search(r"\.\.|…", w[7]):
            out.append({"zh": w[7], "tr": ex_tr(w, lang)})
        if len(out) >= 80:
            break
    random.shuffle(out)
    return out[:n]


# ---------------- chấm phát âm theo chữ và thanh điệu ----------------
_SYL = re.compile(r"(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?(?:iang|iong|uang|ang|eng|ing|ong|ian|iao|uai|uan|van|ai|ei|ao|ou|an|en|in|un|vn|ia|ie|iu|ua|uo|ui|ue|ve|er|a|o|e|i|u|v)(?:r(?![aeiouv]))?")


def _base_char(ch: str) -> str:
    b = re.sub(r"[̀-ͯ]", "", unicodedata.normalize("NFD", ch))
    return "v" if b == "u" and ch in "ǖǘǚǜü" else (b or ch)


def split_py(py: str) -> list[str]:
    """'lǎoshī' -> ['lǎo', 'shī'] (giữ dấu thanh)."""
    py = unicodedata.normalize("NFC", (py or "").strip())
    base = "".join(_base_char(c) for c in py.lower())
    out = []
    for m in _SYL.finditer(base):
        out.append(py[m.start():m.end()].lower())
    return out


CHAR_PY: dict[str, str] = {}
for _w in WORDS:  # bộ từ vựng chính trước (cách đọc chuẩn Đài Loan), từ một chữ được ưu tiên
    for _f in sorted(re.split(r"[／/]", re.sub(r"[()（）]", "", _w[1])), key=len):
        _py = re.split(r"[／/]", _w[2] or "")[0]
        _sy = split_py(_py)
        if _f and len(_sy) == len(_f) and all(is_han(c) for c in _f):
            for _c, _s in zip(_f, _sy):
                if _c not in CHAR_PY or len(_f) == 1:
                    CHAR_PY.setdefault(_c, _s) if len(_f) > 1 else CHAR_PY.__setitem__(_c, _s)
for _e in EXT:
    _sy = split_py(_e[2] or "")
    if len(_sy) == len(_e[0]) and all(is_han(c) for c in _e[0]):
        for _c, _s in zip(_e[0], _sy):
            CHAR_PY.setdefault(_c, _s)
for _p in PLACES:  # địa danh chưa có trong từ điển thì tự thêm để tách từ đúng
    if _p not in FI:
        FI[_p] = ("x", [_p, "", "".join(CHAR_PY.get(_c, "") for _c in _p), "place name"])
CHAR_PY.update({"了": "le", "著": "zhe", "們": "men", "嗎": "ma", "呢": "ne", "吧": "ba"})
for _a, _b in T2S.items():
    if _b not in CHAR_PY and _a in CHAR_PY:
        CHAR_PY[_b] = CHAR_PY[_a]
S2T = {b: a for a, b in T2S.items()}
_TONE_MARK = {"̄": 1, "́": 2, "̌": 3, "̀": 4}


def py_tone(py: str) -> tuple[str, int]:
    """'lǎo' -> ('lao', 3); thanh nhẹ trả 5."""
    s = unicodedata.normalize("NFD", py or "")
    t = next((_TONE_MARK[ch] for ch in s if ch in _TONE_MARK), 5)
    return strip_py(py), t


def pron_score(target: str, heard: str) -> dict:
    """So câu đích với câu máy nghe được, từng chữ một.
    Cùng chữ, hoặc chữ đồng âm cùng thanh (máy chọn nhầm chữ nhưng người đọc đúng) thì đạt.
    Đúng âm nhưng sai thanh được nửa điểm. Sai âm hoặc thiếu chữ thì 0."""
    A = [c for c in target if is_han(c)]
    B = [c for c in heard if is_han(c)]
    n, m = len(A), len(B)

    def sim(a: str, b: str) -> float:
        if a == b or S2T.get(b) == a or T2S.get(a) == b:
            return 1.0
        pa, pb = CHAR_PY.get(a), CHAR_PY.get(b)
        if not pa or not pb:
            return 0.0
        (sa, ta), (sb, tb) = py_tone(pa), py_tone(pb)
        if sa != sb:
            return 0.0
        return 1.0 if ta == tb or 5 in (ta, tb) else 0.5

    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            s = sim(A[i], B[j])
            dp[i][j] = max(dp[i + 1][j], dp[i][j + 1], (dp[i + 1][j + 1] + s) if s else 0.0)
    out, i, j = [], 0, 0
    while i < n:
        if j < m:
            s = sim(A[i], B[j])
            if s and dp[i][j] == dp[i + 1][j + 1] + s:
                out.append((A[i], B[j], s)); i += 1; j += 1; continue
            if dp[i][j] == dp[i][j + 1] and dp[i][j + 1] >= dp[i + 1][j]:
                j += 1; continue
        out.append((A[i], "", 0.0)); i += 1
    items = []
    for a, b, s in out:
        st = "ok" if s == 1 else "tone" if s == 0.5 else "bad"
        items.append({"c": a, "py": CHAR_PY.get(a, ""), "got": b, "gpy": CHAR_PY.get(b, "") if b else "", "st": st})
    score = round(sum(1 if x["st"] == "ok" else 0.5 if x["st"] == "tone" else 0 for x in items) / n * 100) if n else 0
    return {"items": items, "score": score}


def pron_notes(items: list[dict], lang: str) -> str:
    """Lời nhận xét ngắn: chữ nào sai thanh, sai âm hay bị thiếu."""
    vi = lang == "vi"
    out = []
    for x in items:
        if x["st"] == "tone":
            _, t1 = py_tone(x["py"]); _, t2 = py_tone(x["gpy"])
            out.append(f"{x['c']} ({x['py']}) · " + (f"bạn đọc thanh {t2}, cần thanh {t1}" if vi else f"you said tone {t2}, it should be tone {t1}"))
        elif x["st"] == "bad":
            if x["got"]:
                out.append(f"{x['c']} ({x['py']}) · " + (f"máy nghe thành {x['got']} ({x['gpy']})" if vi else f"heard as {x['got']} ({x['gpy']})"))
            else:
                out.append(f"{x['c']} ({x['py']}) · " + ("chưa nghe rõ chữ này" if vi else "this one was not heard"))
    return " | ".join(out[:4])


def pron_html(items: list[dict]) -> str:
    import html as _h
    cls = {"ok": "cok", "tone": "ctone", "bad": "cno"}
    return "".join(f'<span class="{cls[x["st"]]}" title="{_h.escape(x["py"])}">{_h.escape(x["c"])}</span>' for x in items)
