"""Thi thử TOCFL: đề Band A có sẵn hoặc đề mới do Gemini soạn đúng format, phần nghe đọc bằng giọng trình duyệt."""

from __future__ import annotations

import asyncio
import json
import os
import random
import time
from pathlib import Path

import reflex as rx

from . import ai, data
from .state import S
from .ui import busy, err_text, ph, shell

SPEC = json.loads((Path(__file__).parent / "data" / "exam_spec.json").read_text("utf-8"))
ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "assets" / "exam_img"
# Đề nguyên văn (đề mẫu SC-TOP): chỉ dùng riêng. Đặt TT_OFFICIAL=0 khi đưa app lên mạng công khai.
OFFICIAL: dict[str, dict] = {}
if os.getenv("TT_OFFICIAL", "1") == "1":
    for _f in sorted((Path(__file__).parent / "data" / "official").glob("*.json")):
        OFFICIAL[_f.stem] = json.loads(_f.read_text("utf-8"))


def img_url(x: dict | None) -> str:
    if x and (IMG_DIR / f"{x['id']}.jpg").exists():
        return f"/exam_img/{x['id']}.jpg"
    return ""


def img_alt(x: dict | None) -> str:
    return x["prompt"].split(". Photorealistic")[0] if x else ""
CUTS = {"A": (0.51, 0.75), "B": (0.57, 0.76), "C": (0.62, 0.77)}
BANDS = {"A": ("入門基礎級", "A1–A2"), "B": ("進階高階級", "B1–B2"), "C": ("流利精通級", "C1–C2")}
LET = "ABCDEFGH"
PIC_KINDS = {"dlgpic", "sentpic"}
LVL_DESC = {
    "A": "TOCFL Band A (CEFR A1-A2): everyday topics, short sentences, high-frequency words",
    "B": "TOCFL Band B (CEFR B1-B2): work, study, society, news; natural speed",
    "C": "TOCFL Band C (CEFR C1-C2): academic, cultural, professional topics; idioms and formal written language",
}
PART_NAMES = {
    ("listening", "A", 1): ("第一部分 看圖回答", "Phần 1 · Nhìn tranh trả lời", "Part 1 · Picture description"),
    ("listening", "A", 11): ("第二部分 問答理解", "Phần 2 · Hỏi đáp", "Part 2 · Single-round dialogue"),
    ("listening", "A", 29): ("第三部分 對話理解", "Phần 3 · Hội thoại", "Part 3 · Multiple-round dialogue"),
    ("listening", "A", 41): ("第四部分 對話", "Phần 4 · Hội thoại (chọn chữ)", "Part 4 · Dialogue"),
    ("reading", "A", 1): ("第一部分 單句理解", "Phần 1 · Hiểu câu", "Part 1 · Sentence comprehension"),
    ("reading", "A", 16): ("第二部分 看圖釋義", "Phần 2 · Nhìn tranh chọn câu", "Part 2 · Picture description"),
    ("reading", "A", 31): ("第三部分 選詞填空", "Phần 3 · Chọn từ điền chỗ trống", "Part 3 · Gap filling"),
    ("reading", "A", 41): ("第四部分 完成段落", "Phần 4 · Hoàn thành đoạn văn", "Part 4 · Paragraph completion"),
    ("reading", "A", 46): ("第五部分 閱讀理解", "Phần 5 · Đọc hiểu", "Part 5 · Reading comprehension"),
}


def part_name(sk: str, band: str, frm: int) -> tuple[str, str, str]:
    if (sk, band, frm) in PART_NAMES:
        return PART_NAMES[(sk, band, frm)]
    if sk == "listening":
        return ("第一部分 對話", "Phần 1 · Hội thoại", "Part 1 · Dialogue") if frm == 1 else ("第二部分 段落", "Phần 2 · Đoạn nói", "Part 2 · Monologue")
    return ("第一部分 選詞填空", "Phần 1 · Chọn từ điền chỗ trống", "Part 1 · Gap filling") if frm == 1 else ("第二部分 閱讀理解", "Phần 2 · Đọc hiểu", "Part 2 · Reading comprehension")


def normalize(test: dict) -> dict:
    """Đưa đề về dạng các màn hình (screen) và câu hỏi đánh số."""
    out = {"id": test["id"], "band": test["band"], "title": test["title"], "secs": {}}
    for sk in ("listening", "reading"):
        sec = test.get(sk)
        if not sec:
            continue
        Sx = {"time": sec.get("time", 60), "parts": [], "screens": [], "qs": []}
        for pi, p in enumerate(sec["parts"]):
            Sx["parts"].append({"zh": p.get("zh", ""), "vi": p.get("vi", ""), "en": p.get("en", ""), "instr": p.get("instr") or {}, "repeat": p.get("repeat", 1), "type": p["type"]})
            num = [p["from"]]

            def add(scr, q):
                q["num"], q["part"], q["scr"] = num[0], pi, len(Sx["screens"])
                num[0] += 1
                Sx["qs"].append(q)
                scr["qs"].append(q["num"])

            def sh(o, a):
                if not p.get("shuffle"):
                    return o, a
                r = random.Random(f"{test['id']}{sk}{num[0]}")
                idx = list(range(len(o)))
                r.shuffle(idx)
                return [o[i] for i in idx], idx.index(a)

            t = p["type"]
            if t in ("picq", "dlgpic", "dlgtxt"):
                for it in p["items"]:
                    scr = {"part": pi, "kind": t, "pic": it.get("pic", ""), "cap": it.get("cap", ""), "d": it.get("script") or it.get("d") or [], "q": it.get("q", ""), "qs": [],
                           "img": it.get("img"), "audio": it.get("audio", "")}
                    o, a = sh(it["o"], it["a"])
                    add(scr, {"kind": t, "o": o, "a": a, "q": it.get("q", ""), "o_img": it.get("o_img")})
                    Sx["screens"].append(scr)
            elif t == "grp":
                for g in p["groups"]:
                    scr = {"part": pi, "kind": "grp", "d": g.get("d") or [], "mono": g.get("mono", ""), "intro": g.get("intro", ""), "qs": []}
                    for q in g["qs"]:
                        add(scr, {"kind": "grp", "o": q["o"], "a": q["a"], "q": q.get("q", "")})
                    Sx["screens"].append(scr)
            elif t in ("sentpic", "picsent", "gap"):
                gimg = None
                for it in p["items"]:
                    if it.get("img") and t == "gap":
                        gimg = it["img"]
                    scr = {"part": pi, "kind": t, "qs": [], "img": it.get("img") if t != "gap" else gimg, "notice": it.get("notice", "")}
                    o, a = sh(it["o"], it["a"])
                    add(scr, {"kind": t, "s": it.get("s", ""), "pic": it.get("pic", ""), "cap": it.get("cap", ""), "o": o, "a": a, "o_img": it.get("o_img")})
                    Sx["screens"].append(scr)
            elif t == "para":
                for k, a in enumerate(p["answers"]):
                    scr = {"part": pi, "kind": "para", "qs": []}
                    add(scr, {"kind": "para", "text": p["text"], "o": p["opts"], "a": a, "blank": p["from"] + k})
                    Sx["screens"].append(scr)
            elif t in ("read", "gapset"):
                for g in p["groups"]:
                    for q in g["qs"]:
                        scr = {"part": pi, "kind": t, "qs": []}
                        add(scr, {"kind": t, "text": g["text"], "q": q.get("q", ""), "o": q["o"], "a": q["a"], "blank": num[0] if t == "gapset" else None})
                        Sx["screens"].append(scr)
        out["secs"][sk] = Sx
    return out


def audio_lines(scr: dict, Sx: dict) -> list[list[str]]:
    qs = [q for q in Sx["qs"] if q["num"] in scr["qs"]]
    k = scr["kind"]
    if k == "picq":
        q = qs[0]
        return [["", scr["q"]]] + [["", f"{LET[i]}，{o}"] for i, o in enumerate(q["o"])]
    lines = []
    if scr.get("intro"):
        lines.append(["", scr["intro"]])
    lines += [[sp, t] for sp, t in scr.get("d") or []]
    if scr.get("mono"):
        lines.append(["", scr["mono"]])
    for q in qs:
        if q.get("q"):
            lines.append(["", "問：" + q["q"] if k in ("dlgpic", "dlgtxt") else q["q"]])
    return lines


_FIRST_A = next((k for k, v in OFFICIAL.items() if v["band"] == "A"), "")


class Exam(S):
    band: str = "A"
    paper: str = "off:" + _FIRST_A if _FIRST_A else "builtin"
    mode: str = "real"
    secsel: str = "both"
    phase: str = ""  # "" | making | room | result
    made: int = 0
    jobs: int = 0
    make_err: str = ""
    _T: dict = {}
    _order: list[str] = []
    _ans: dict[str, dict[str, int]] = {}
    si: int = 0
    scr_i: int = 0
    n_scr: int = 0
    sec_name: str = ""
    sec_key: str = ""
    deadline: int = 0
    scr: dict[str, str] = {}
    lines: list[dict[str, str]] = []
    sq: list[dict[str, str]] = []
    sopts: list[list[str]] = []
    oimgs: list[dict[str, str]] = []
    picked: dict[str, int] = {}
    show_tr: bool = False
    res: list[dict[str, str]] = []
    res_parts: list[dict[str, str]] = []
    review: list[dict[str, str]] = []
    explain: dict[str, str] = {}
    exp_busy: str = ""

    @rx.var
    def officials(self) -> list[dict[str, str]]:
        return [{"k": "off:" + k, "t": v["title"].get(self.lang) or v["title"]["en"], "zh": v["title"]["zh"]} for k, v in OFFICIAL.items() if v["band"] == self.band]

    @rx.var
    def bands(self) -> list[dict[str, str]]:
        return [{"k": k, "zh": v[0], "cefr": v[1]} for k, v in BANDS.items()]

    @rx.event
    def set_band(self, b: str):
        self.band = b
        offs = [k for k, v in OFFICIAL.items() if v["band"] == b]
        if offs:
            self.paper = "off:" + offs[0]
        elif b != "A":
            self.paper = "ai"

    @rx.event
    def set_paper(self, v: str):
        self.paper = v

    @rx.event
    def set_mode(self, v: str):
        self.mode = v

    @rx.event
    def set_secsel(self, v: str):
        self.secsel = v

    @rx.event
    def restart(self):
        self.phase = ""
        return rx.call_script("window.tt.stop()")

    # ----- vào phòng thi -----
    @rx.event
    def begin(self):
        if self.paper.startswith("off:") and self.paper[4:] in OFFICIAL:
            self._start(OFFICIAL[self.paper[4:]])
            return self._render()
        if self.paper == "builtin" and self.band == "A":
            self._start(data.EXAM_A1)
            return self._render()
        self.phase, self.made, self.jobs, self.make_err = "making", 0, 0, ""
        return Exam.make_paper

    def _start(self, test: dict):
        self._T = normalize(test)
        order = ["listening", "reading"] if self.secsel == "both" else (["listening"] if self.secsel == "L" else ["reading"])
        self._order = [s for s in order if s in self._T["secs"]] or list(self._T["secs"])  # đề chỉ có phần đọc (C1) vẫn vào được
        self._ans = {s: {} for s in self._order}
        self.si, self.scr_i, self.phase, self.explain = 0, 0, "room", {}
        self._enter_sec()

    def _enter_sec(self):
        sk = self._order[self.si]
        Sx = self._T["secs"][sk]
        self.sec_key = sk
        self.sec_name = self._tx("L" if sk == "listening" else "R")
        self.n_scr = len(Sx["screens"])
        self.scr_i = 0
        self.deadline = int(time.time() * 1000) + Sx["time"] * 60_000 if self.mode == "real" else 0

    def _render(self):
        sk = self.sec_key
        Sx = self._T["secs"][sk]
        scr = Sx["screens"][self.scr_i]
        P = Sx["parts"][scr["part"]]
        qs = [q for q in Sx["qs"] if q["num"] in scr["qs"]]
        k = scr["kind"]
        listening = sk == "listening"
        text = qs[0].get("text", "") if qs else ""
        if k == "para" and qs:
            text = text.replace(f"({qs[0]['blank']})", f"【{qs[0]['blank']}】")
        if k == "gapset" and qs:
            text = text.replace(f"({qs[0]['blank']})", f"【{qs[0]['blank']}】")
        self.scr = {
            "kind": k, "part": P.get(self.lang) or P.get("en", ""), "part_zh": P.get("zh", ""), "instr": (P.get("instr") or {}).get(self.lang) or (P.get("instr") or {}).get("en", ""),
            "pic": scr.get("pic", "") or (qs[0].get("pic", "") if qs else ""), "cap": scr.get("cap", "") or (qs[0].get("cap", "") if qs else ""),
            "text": text, "listen": "1" if listening else "", "first": "1" if self.scr_i == 0 or Sx["screens"][self.scr_i - 1]["part"] != scr["part"] else "",
            "pos": f"{self.scr_i + 1}/{self.n_scr}", "last": "1" if self.scr_i == self.n_scr - 1 else "",
            "img": img_url(scr.get("img")), "img_alt": img_alt(scr.get("img")), "notice": scr.get("notice", ""),
        }
        oi = qs[0].get("o_img") if qs else None
        self.oimgs = [{"url": img_url(x), "alt": img_alt(x)} for x in oi] if oi else []
        self.lines = [{"sp": sp, "t": t} for sp, t in audio_lines(scr, Sx)] if listening else []
        self.sq = [{"num": str(q["num"]), "q": q.get("q", "") if (not listening or k == "grp") else "", "s": q.get("s", ""), "pic": "1" if k in PIC_KINDS else "",
                    "letters": "1" if (k == "picq" or q.get("o_img")) else "", "imgopt": "1" if q.get("o_img") else ""} for q in qs]
        self.sopts = [[LET[i] for i in range(len(q["o"]))] if k == "picq" else list(q["o"]) for q in qs]
        A = self._ans.get(sk, {})
        self.picked = {str(q["num"]): A[str(q["num"])] for q in qs if str(q["num"]) in A}
        self.show_tr = False
        if listening and scr.get("audio"):
            return rx.call_script(f"window.tt.playAudio('/audio/{scr['audio']}')")
        if listening:
            rep = P.get("repeat", 1)
            return rx.call_script("window.tt.speakSeq(" + json.dumps([[l["sp"], l["t"]] for l in self.lines], ensure_ascii=False) + f",{rep})")
        return rx.call_script("window.tt.stop()")

    @rx.event
    def pick(self, num: str, j: int):
        self._ans[self.sec_key][num] = j
        self.picked = {**self.picked, num: j}

    @rx.event
    def play(self):
        sk = self.sec_key
        scr = self._T["secs"][sk]["screens"][self.scr_i]
        if scr.get("audio"):
            return rx.call_script(f"window.tt.playAudio('/audio/{scr['audio']}')")
        return rx.call_script("window.tt.speakSeq(" + json.dumps([[l["sp"], l["t"]] for l in self.lines], ensure_ascii=False) + ",1)")

    @rx.event
    def toggle_tr(self):
        self.show_tr = not self.show_tr

    @rx.event
    def next_scr(self):
        if self.scr_i < self.n_scr - 1:
            self.scr_i += 1
            return self._render()
        return Exam.next_sec

    @rx.event
    def prev_scr(self):
        if self.scr_i > 0:
            self.scr_i -= 1
            return self._render()
        return None

    @rx.event
    def next_sec(self):
        if self.si < len(self._order) - 1:
            self.si += 1
            self._enter_sec()
            return self._render()
        return Exam.finish

    @rx.event
    def finish(self):
        band = self._T["band"]
        cut = CUTS.get(band, CUTS["A"])
        self.res, self.res_parts, self.review = [], [], []
        for sk in self._order:
            Sx, A = self._T["secs"][sk], self._ans[sk]
            graded = [q for q in Sx["qs"] if q["a"] >= 0]
            ok = sum(1 for q in graded if A.get(str(q["num"])) == q["a"])
            n = len(graded)
            p = ok / n if n else 0
            lv = 2 if p >= cut[1] else 1 if p >= cut[0] else 0
            self.res.append({"sk": self._tx("L" if sk == "listening" else "R"), "ok": str(ok), "n": str(n), "pct": str(round(p * 100)), "sc": str(round(p * 80)), "lv": self._tx(f"lv{band}{lv}")})
            for pi, P in enumerate(Sx["parts"]):
                qs = [q for q in Sx["qs"] if q["part"] == pi and q["a"] >= 0]
                self.res_parts.append({"sk": self._tx("L" if sk == "listening" else "R"), "name": P.get(self.lang) or P.get("en", ""), "ok": str(sum(1 for q in qs if A.get(str(q["num"])) == q["a"])), "n": str(len(qs))})
            for q in Sx["qs"]:
                scr = Sx["screens"][q["scr"]]
                if sk == "listening":
                    ctx = " ".join(f"{a}：{b}" for a, b in scr.get("d") or []) + (" " + scr["mono"] if scr.get("mono") else "") + (" 問：" + (q.get("q") or scr.get("q", "")) if (q.get("q") or scr.get("q")) else "") + (" " + scr["pic"] if scr.get("pic") else "")
                else:
                    ctx = q.get("s") or q.get("q") or q.get("pic") or ""
                    if q.get("text"):
                        ctx = q["text"][:220] + ("…" if len(q["text"]) > 220 else "") + ("  " + q["q"] if q.get("q") else "")
                you = A.get(str(q["num"]))
                if q["a"] < 0:
                    continue
                self.review.append({
                    "key": f"{sk}:{q['num']}", "num": str(q["num"]), "sk": "L" if sk == "listening" else "R", "ok": "1" if you == q["a"] else "",
                    "you": LET[you] if you is not None else "—", "ans": LET[q["a"]], "ctx": ctx.strip(),
                    "opts": "   ".join(f"{LET[i]}. {o}" for i, o in enumerate(q["o"])), "right": str(q["o"][q["a"]]),
                })
        self.phase = "result"
        return [rx.call_script("window.tt.stop()"), rx.scroll_to("top")]

    # ----- AI giải thích -----
    @rx.event(background=True)
    async def explain_q(self, key: str):
        async with self:
            r = next((x for x in self.review if x["key"] == key), None)
            if not r:
                return
            lang, user = self.lang, self._user()
            self.exp_busy = key
        prompt = (
            f"Explain briefly in {ai.LANG_NAME[lang]} why the correct answer of this TOCFL question is {r['ans']} ({r['right']}). "
            f"Context: {r['ctx']}\nOptions: {r['opts']}\nThe learner chose {r['you']}. Mention the key word or grammar point. 2-4 sentences, plain text."
        )
        try:
            txt = await ai.generate(prompt, user=user, temperature=0.3)
        except ai.AIError as e:
            txt = self._ai_err(e)
        async with self:
            self.explain = {**self.explain, key: txt}
            self.exp_busy = ""

    # ----- đề do AI soạn -----
    @rx.event(background=True)
    async def make_paper(self):
        async with self:
            band, user, lang = self.band, self._user(), self.lang
        jobs = []
        for sk in ("listening", "reading"):
            for typ, frm, to, spec in SPEC["AISPEC"][band][sk]:
                n = to - frm + 1
                chunks = ([-(-n // 2), n // 2] if n > 14 else [n]) if typ in ("grp", "read") else [n]
                f = frm
                for c in chunks:
                    jobs.append({"pid": f"{sk}{frm}", "sk": sk, "type": typ, "pfrom": frm, "from": f, "to": f + c - 1, "n": c,
                                 "spec": spec.replace("{n}", str(c)).replace("{from}", str(f)).replace("{to}", str(f + c - 1))})
                    f += c
        async with self:
            self.jobs = len(jobs)

        async def run(j):
            shape = "the object" if j["type"] == "para" else ('{"groups": [...]}' if j["type"] in ("grp", "read", "gapset") else '{"items": [...]}')
            prompt = (
                f"You write questions for a {LVL_DESC[band]} {j['sk']} mock test, in Traditional Chinese with Taiwan usage. Make every question have exactly one clearly correct option, "
                f"plausible distractors, and vary the position of the correct answer. {j['spec']}\nWrite {'the object' if j['type'] == 'para' else 'exactly ' + str(j['n']) + ' questions'}. Answer only with JSON: {shape}."
            )
            for k in range(3):
                if k:
                    await asyncio.sleep(3 * k)
                try:
                    r = await ai.generate_json(prompt, user=user, smart=True, temperature=0.8)
                    ok = False
                    if j["type"] == "para":
                        ok = bool(r.get("text") and r.get("opts") and len(r.get("answers", [])) == 5)
                    else:
                        arr = r.get("items") or r.get("groups")
                        if isinstance(arr, list):
                            cnt = len(arr) if r.get("items") else sum(len(g.get("qs", [])) for g in arr)
                            ok = cnt >= j["n"]
                    if ok:
                        async with self:
                            self.made += 1
                        return r
                except ai.AIError as e:
                    print(f"[tt.exam] AI paper part {j['pid']} try {k + 1}: {e.code} {getattr(e, 'detail', '')[:160]}", flush=True)
                    if e.code in ("no_key", "limit", "busy"):
                        raise
            raise ai.AIError("failed")

        try:
            res = await asyncio.gather(*[run(j) for j in jobs])
        except ai.AIError as e:
            async with self:
                self.make_err = self._ai_err(e)
                self.phase = ""
            return
        test = {"id": f"AI-{band}-{int(time.time())}", "band": band, "title": {"zh": BANDS[band][0] + " AI模擬測驗", "vi": f"Band {band} · Đề do AI soạn", "en": f"Band {band} · AI-written paper"},
                "listening": {"time": 60, "parts": []}, "reading": {"time": 60, "parts": []}}
        for j, r in zip(jobs, res):
            nm = part_name(j["sk"], band, j["pfrom"])
            rep = 2 if band == "A" and j["type"] != "dlgtxt" else 1
            base = {"pid": j["pid"], "type": j["type"], "zh": nm[0], "vi": nm[1], "en": nm[2], "from": j["from"], "to": j["to"], "repeat": rep, "instr": SPEC["INSTR"].get(j["type"], {})}
            if j["type"] == "para":
                test[j["sk"]]["parts"].append({**base, "text": r["text"], "opts": r["opts"], "answers": r["answers"]})
            elif r.get("items"):
                test[j["sk"]]["parts"].append({**base, "items": r["items"][: j["n"]]})
            else:
                left, gs = j["n"], []
                for g in r["groups"]:
                    if left <= 0:
                        break
                    qs = g.get("qs", [])[:left]
                    left -= len(qs)
                    gs.append({**g, "qs": qs})
                test[j["sk"]]["parts"].append({**base, "groups": gs})
        for sk in ("listening", "reading"):
            merged = []
            for p in test[sk]["parts"]:
                if merged and merged[-1]["pid"] == p["pid"] and "groups" in merged[-1] and "groups" in p:
                    merged[-1]["groups"] += p["groups"]
                    merged[-1]["to"] = p["to"]
                else:
                    merged.append(p)
            test[sk]["parts"] = merged
        async with self:
            try:
                self._start(test)
                ev = self._render()
            except Exception:  # noqa: BLE001
                self.make_err = self._tx("ai_failed")
                self.phase = ""
                return
        yield ev


# ======================= giao diện =======================
def choice(on, title, desc, click, icon) -> rx.Component:
    return rx.el.button(
        rx.el.div(ph(icon, 26), style={"color": "var(--zhu)"}),
        rx.el.div(rx.el.b(title), rx.el.div(desc, class_name="muted", style={"margin_top": "2px"})),
        class_name=rx.cond(on, "xband on", "xband"), on_click=click, style={"display": "flex", "gap": "12px", "align_items": "flex-start"}, type="button",
    )


def pick_view() -> rx.Component:
    return rx.el.div(
        rx.el.div(rx.el.span("考", class_name="seal", style={"width": "54px", "height": "54px", "font_size": "30px"}),
                  rx.el.div(rx.el.h1(S.t["exam_t"], class_name="h2"), rx.el.p(S.t["exam_lead"], class_name="muted", style={"margin": "4px 0 0"})), class_name="row mb-2"),
        rx.el.h3(S.t["band"], class_name="h3 mt-2 mb-2"),
        rx.el.div(rx.foreach(Exam.bands, lambda b: rx.el.button(rx.el.div(b["zh"], class_name="zh"), rx.el.div("Band " + b["k"] + " · " + b["cefr"], class_name="muted"),
                                                              class_name=rx.cond(Exam.band == b["k"], "xband on", "xband"), on_click=Exam.set_band(b["k"]))), class_name="xbands"),
        rx.el.h3(S.t["paper"], class_name="h3 mt-3 mb-2"),
        rx.el.div(
            rx.foreach(Exam.officials, lambda o: choice(Exam.paper == o["k"], o["t"], o["zh"], Exam.set_paper(o["k"]), "seal-check")),
            rx.cond(Exam.band == "A", choice(Exam.paper == "builtin", S.t["builtin"], S.t["builtin_d"], Exam.set_paper("builtin"), "file-text")),
            choice(Exam.paper == "ai", S.t["ai_paper"], S.t["ai_paper_d"], Exam.set_paper("ai"), "sparkle"),
            class_name="grid-2",
        ),
        rx.el.h3(S.t["mode"], class_name="h3 mt-3 mb-2"),
        rx.el.div(choice(Exam.mode == "real", S.t["real"], S.t["real_d"], Exam.set_mode("real"), "timer"), choice(Exam.mode == "practice", S.t["practice"], S.t["practice_d"], Exam.set_mode("practice"), "headphones"), class_name="grid-2"),
        rx.el.h3(S.t["sec"], class_name="h3 mt-3 mb-2"),
        rx.el.div(*[rx.el.button(S.t[k], class_name=rx.cond(Exam.secsel == v, "chip on", "chip"), on_click=Exam.set_secsel(v)) for v, k in [("both", "both"), ("L", "L"), ("R", "R")]], class_name="row"),
        err_text(Exam.make_err),
        rx.el.div(rx.el.button(ph("door-open"), S.t["begin"], class_name="btn", on_click=Exam.begin), class_name="row mt-3"),
    )


def making_view() -> rx.Component:
    return rx.el.div(
        rx.el.div(rx.el.span("考", class_name="seal", style={"width": "64px", "height": "64px", "font_size": "36px"}), class_name="center"),
        rx.el.p(rx.el.span(ph("circle-notch"), class_name="busy"), " ", S.t["ai_paper"], class_name="lead center mt-2", style={"margin": "16px auto"}),
        rx.el.div(rx.el.i(style={"width": (Exam.made * 100 / rx.cond(Exam.jobs > 0, Exam.jobs, 1)).to_string() + "%"}), class_name="bar", style={"max_width": "420px", "margin": "0 auto"}),
        rx.el.p(Exam.made.to_string() + " / " + Exam.jobs.to_string(), class_name="muted center"),
        class_name="paper-sheet", style={"max_width": "560px", "margin": "40px auto"},
    )


def q_block(q: dict, qi) -> rx.Component:
    num = q["num"]
    p = Exam.picked
    sel = p.contains(num)

    def ob(o, j):
        on = sel & (p[num] == j)
        return rx.el.button(rx.el.b(rx.match(j, (0, "A"), (1, "B"), (2, "C"), (3, "D"), (4, "E"), (5, "F"), ""), style={"margin_right": "10px", "color": "var(--zhu)"}),
                            rx.cond(q["letters"] == "1", "", rx.el.span(o, class_name=rx.cond(q["pic"] == "1", "picopt", "zh"))),
                            class_name=rx.cond(on, "opt sel", "opt"), on_click=Exam.pick(num, j), type="button",
                            style={"text_align": rx.cond(q["letters"] == "1", "center", "left")})

    def io(x, j):
        on = sel & (p[num] == j)
        return rx.el.button(
            rx.cond(x["url"] != "", rx.el.img(src=x["url"], alt=x["alt"]), rx.el.span(x["alt"], class_name="xph-txt")),
            rx.el.b(rx.match(j, (0, "A"), (1, "B"), (2, "C"), ""), class_name="xlet"),
            class_name=rx.cond(on, "imgopt sel", "imgopt"), on_click=Exam.pick(num, j), type="button")

    return rx.el.div(
        rx.el.div(rx.el.b(num + ". "), rx.cond(q["s"] != "", rx.el.span(q["s"], class_name="zh", style={"font_size": "22px"})), rx.cond(q["q"] != "", rx.el.span(q["q"], class_name="zh", style={"font_size": "19px"}))),
        rx.cond(q["imgopt"] == "1",
                rx.el.div(rx.foreach(Exam.oimgs, io), class_name="imgopts mt-1"),
                rx.el.div(rx.foreach(Exam.sopts[qi], ob), class_name="opts mt-1", style={"grid_template_columns": rx.cond(q["letters"] == "1", "repeat(3, 1fr)", "1fr 1fr")})),
        class_name="mb-2",
    )


def room_view() -> rx.Component:
    s = Exam.scr
    return rx.el.div(
        rx.el.div(
            rx.el.b(Exam.sec_name),
            rx.el.span(s["pos"], class_name="muted"),
            rx.el.div(style={"flex": "1"}),
            rx.cond(Exam.deadline > 0, rx.el.span("60:00", id="xtimer", class_name="timer", on_mount=rx.call_script("window.tt.timer('xtimer'," + Exam.deadline.to_string() + ")"))),
            rx.el.button(S.t["submit"], class_name="btn-2", on_click=Exam.finish),
            class_name="xbar",
        ),
        rx.el.div(
            rx.el.div(s["part_zh"], class_name="zh", style={"font_size": "20px", "font_weight": "700"}),
            rx.el.div(s["part"], class_name="muted"),
            rx.cond(s["first"] == "1", rx.el.p(s["instr"], class_name="card-flat mt-1", style={"font_size": "14.5px"})),
            rx.cond(s["listen"] == "1", rx.el.div(
                rx.el.button(ph("speaker-high"), rx.cond(Exam.mode == "practice", S.t["replay"], S.t["play"]), class_name="btn-2", on_click=Exam.play, disabled=Exam.mode == "real"),
                rx.cond(Exam.mode == "practice", rx.el.button(ph("article"), "Transcript", class_name="btn-ghost", on_click=Exam.toggle_tr)),
                class_name="row mt-2")),
            rx.cond(Exam.show_tr, rx.el.div(rx.foreach(Exam.lines, lambda l: rx.el.div(rx.cond(l["sp"] != "", l["sp"] + "：", ""), l["t"], class_name="zh")), class_name="card-flat mt-1")),
            rx.cond(s["pic"] != "", rx.el.div(s["pic"], rx.cond(s["cap"] != "", rx.el.div(s["cap"], class_name="zh", style={"font_size": "18px"})), class_name="pic mt-2")),
            rx.cond(s["img"] != "", rx.el.img(src=s["img"], alt=s["img_alt"], class_name="xphoto mt-2"),
                    rx.cond(s["img_alt"] != "", rx.el.div(ph("image", 28), rx.el.span(s["img_alt"]), class_name="xph-empty mt-2"))),
            rx.cond(s["notice"] != "", rx.el.div(s["notice"], class_name="notice mt-2")),
            rx.cond(s["text"] != "", rx.el.div(s["text"], class_name="passage mt-2")),
            rx.el.div(rx.foreach(Exam.sq, q_block), class_name="mt-2"),
            rx.el.div(
                rx.cond(s["listen"] != "1", rx.el.button(ph("arrow-left"), class_name="btn-2", on_click=Exam.prev_scr)),
                rx.el.div(style={"flex": "1"}),
                rx.cond(s["last"] == "1", rx.el.button(S.t["next_sec"], ph("arrow-right"), class_name="btn", on_click=Exam.next_sec), rx.el.button(S.t["next"], ph("arrow-right"), class_name="btn", on_click=Exam.next_scr)),
                class_name="row mt-2",
            ),
            class_name="paper-sheet",
        ),
        class_name="xroom",
    )


def result_view() -> rx.Component:
    def rv(r: dict) -> rx.Component:
        return rx.el.details(
            rx.el.summary(rx.el.b(r["sk"] + " " + r["num"] + ". "), rx.cond(r["ok"] == "1", rx.el.span("✓", class_name="ok-t"), rx.el.span("✗", class_name="err")), " ", S.t["yours"] + ": " + r["you"] + " · " + S.t["ans"] + ": " + r["ans"]),
            rx.el.p(r["ctx"], class_name="zh", style={"font_size": "17px"}),
            rx.el.p(r["opts"], class_name="zh"),
            rx.cond(Exam.explain.contains(r["key"]), rx.el.p(Exam.explain[r["key"]], class_name="card-flat"),
                    rx.el.button(ph("sparkle"), S.t["explain"], class_name="chip", on_click=Exam.explain_q(r["key"]), disabled=Exam.exp_busy != "")),
            rx.cond(Exam.exp_busy == r["key"], busy(True)),
            class_name=rx.cond(r["ok"] == "1", "rv g", "rv b"), style={"margin_bottom": "8px"},
        )

    return rx.el.div(
        rx.el.h1(S.t["result"], class_name="h2", id="top"),
        rx.el.div(rx.foreach(Exam.res, lambda r: rx.el.div(
            rx.el.h3(r["sk"], class_name="h3"),
            rx.el.div(rx.el.b(r["ok"], style={"font_size": "40px"}), " / " + r["n"] + " ", S.t["raw"]),
            rx.el.div(rx.el.i(style={"width": r["pct"] + "%"}), class_name="bar"),
            rx.el.p(rx.el.b(S.t["scaled"] + ": "), r["sc"] + "/80"),
            rx.el.p(rx.el.b(S.t["lv_est"] + ": "), r["lv"]),
            class_name="card")), class_name="grid-2 mt-2"),
        rx.el.div(rx.foreach(Exam.res_parts, lambda p: rx.el.div(rx.el.span(p["sk"] + " · " + p["name"], style={"flex": "1"}), rx.el.b(p["ok"] + "/" + p["n"]), class_name="row", style={"padding": "6px 0", "border_bottom": "1px dashed var(--line)"})), class_name="card mt-2"),
        rx.el.p(S.t["lv_note"], class_name="muted mt-1"),
        rx.el.h2(S.t["review"], class_name="h2 mt-3 mb-2"),
        rx.foreach(Exam.review, rv),
        rx.el.button(ph("arrow-counter-clockwise"), S.t["again"], class_name="btn mt-2", on_click=Exam.restart),
    )


def exam_page() -> rx.Component:
    return shell(rx.match(Exam.phase, ("making", making_view()), ("room", room_view()), ("result", result_view()), pick_view()))
