"""Gia sư AI: trò chuyện, luyện phát âm, truyện và nhập vai, camera, chấm bài viết. Tất cả gọi Gemini."""

from __future__ import annotations

import base64
import json
import random

import reflex as rx

from . import ai, data
from .state import S, day_no, today
from .ui import busy, err_text, ph, say_js, shell, spk

TOPICS = ["tp_self", "tp_food", "tp_travel", "tp_life", "tp_work"]
TOPIC_EN = {"tp_self": "introducing yourself", "tp_food": "food and eating out", "tp_travel": "travel in Taiwan", "tp_life": "daily life in Taiwan", "tp_work": "study and work"}
SCEN = [
    ("night", "storefront", "a stall owner at a Taipei night market"),
    ("doctor", "stethoscope", "a doctor at a neighbourhood clinic"),
    ("rent", "key", "a landlord showing a room for rent"),
    ("mrt", "train-simple", "a staff member at an MRT information desk"),
    ("job", "briefcase", "an interviewer for a part-time job at a café"),
    ("bank", "bank", "a bank clerk helping open an account"),
]
SCEN_ROLE = {k: r for k, _, r in SCEN}
WTASK = {
    "A": [("介紹你的家人", "Introduce your family", "Giới thiệu gia đình bạn", 80), ("寫一張紙條給室友，說你今天晚上不回家吃飯", "Leave a note for your roommate: you won't be home for dinner", "Viết giấy nhắn cho bạn cùng phòng: tối nay bạn không về ăn cơm", 60), ("你週末常做什麼？", "What do you usually do at weekends?", "Cuối tuần bạn thường làm gì?", 80)],
    "B": [("寫一封電子郵件給房東，說明房間的問題並請他處理", "Email your landlord about a problem in your room", "Viết email cho chủ nhà về sự cố trong phòng và nhờ xử lý", 250), ("你覺得學生應該打工嗎？請說明你的看法", "Should students have part-time jobs?", "Sinh viên có nên đi làm thêm không? Nêu quan điểm", 250)],
    "C": [("科技讓人與人之間的距離更近還是更遠？", "Does technology bring people closer or push them apart?", "Công nghệ khiến con người gần nhau hơn hay xa nhau hơn?", 400), ("談談台灣的高齡化社會及其因應方式", "Taiwan's ageing society and how to respond", "Xã hội già hóa ở Đài Loan và cách ứng phó", 400)],
}


def _align(target: str, heard: str) -> tuple[list[dict[str, str]], int]:
    A = [c for c in target if data.is_han(c)]
    B = [c for c in heard if data.is_han(c)]
    n, m = len(A), len(B)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = dp[i + 1][j + 1] + 1 if A[i] == B[j] else max(dp[i + 1][j], dp[i][j + 1])
    ok = [False] * n
    i = j = 0
    while i < n and j < m:
        if A[i] == B[j]:
            ok[i] = True
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    score = round(sum(ok) / n * 100) if n else 0
    return [{"c": c, "ok": "1" if o else ""} for c, o in zip(A, ok)], score


class Tutor(S):
    tab: str = "chat"
    level: str = ""
    # chat
    topic: str = "tp_self"
    msgs: list[dict[str, str]] = []
    msg: str = ""
    chat_busy: bool = False
    chat_err: str = ""
    listening: str = ""  # "" | chat | voice | rp
    mic_err: str = ""
    # nói chuyện trực tiếp: nghe → gửi → cô trả lời bằng giọng nói → tự nghe tiếp
    live: bool = False
    live_where: str = ""  # chat | rp
    live_phase: str = ""  # listen | think | speak
    live_miss: int = 0
    # voice
    sents: list[dict[str, str]] = []
    target: str = ""
    target_tr: str = ""
    heard: str = ""
    curve: str = ""
    aligned: list[dict[str, str]] = []
    v_score: int = -1
    v_py: str = ""
    v_issues: list[dict[str, str]] = []
    v_overall: str = ""
    v_busy: bool = False
    v_err: str = ""
    v_auto: str = ""
    # story / role-play
    sub: str = "st"
    st_title: str = ""
    st_lines: list[dict[str, str]] = []
    st_new: list[dict[str, str]] = []
    st_qs: list[dict[str, str]] = []
    st_opts: list[list[str]] = []
    st_pick: list[int] = []
    st_busy: bool = False
    st_err: str = ""
    scen: str = ""
    rp: list[dict[str, str]] = []
    rp_busy: bool = False
    rp_err: str = ""
    rp_eval: dict[str, str] = {}
    rp_fix: list[dict[str, str]] = []
    rp_phr: list[str] = []
    # camera
    cam: str = "photo"
    img_url: str = ""
    c_sum: str = ""
    c_lines: list[dict[str, str]] = []
    c_words: list[dict[str, str]] = []
    c_added: list[str] = []
    c_busy: bool = False
    c_err: str = ""
    hand_w: dict[str, str] = {}
    hand_res: dict[str, str] = {}
    # writing
    band: str = "A"
    task_i: int = 0
    essay: str = ""
    w_res: dict[str, str] = {}
    w_fix: list[dict[str, str]] = []
    w_busy: bool = False
    w_err: str = ""

    def _level(self) -> int:
        return self._lv()

    @rx.var
    def last_ai(self) -> dict[str, str]:
        for m in reversed(self.msgs):
            if m["role"] == "ai":
                return m
        return {"zh": "", "py": "", "tr": "", "role": "ai", "fix": ""}

    @rx.var
    def last_me(self) -> str:
        for m in reversed(self.msgs):
            if m["role"] == "me":
                return m["zh"]
        return ""

    @rx.var
    def lvname(self) -> str:
        return data.LEVELS[str(self._lv())]["cefr"]

    @rx.var
    def topics(self) -> list[dict[str, str]]:
        return [{"k": k, "t": self._tx(k)} for k in TOPICS]

    @rx.var
    def scens(self) -> list[dict[str, str]]:
        return [{"k": k, "icon": ic, "t": self._tx("sc_" + k)} for k, ic, _ in SCEN]

    @rx.var
    def scen_name(self) -> str:
        return self._tx("sc_" + self.scen) if self.scen else ""

    @rx.var
    def tasks(self) -> list[dict[str, str]]:
        return [{"i": str(i), "zh": t[0], "tr": t[2] if self.lang == "vi" else t[1], "n": str(t[3])} for i, t in enumerate(WTASK[self.band])]

    @rx.var
    def task(self) -> dict[str, str]:
        t = WTASK[self.band][min(self.task_i, len(WTASK[self.band]) - 1)]
        return {"zh": t[0], "tr": t[2] if self.lang == "vi" else t[1], "n": str(t[3])}

    @rx.var
    def essay_n(self) -> int:
        return sum(1 for c in self.essay if data.is_han(c))

    @rx.var
    def known_n(self) -> int:
        return len(self._known())

    def _known(self) -> list[str]:
        st = self._ch()
        ws = [data.form(data.BY_ID[int(k)]) for k, r in (st.get("W") or {}).items() if r[0] >= 1 and int(k) in data.BY_ID]
        if len(ws) < 40:
            lv = self._lv()
            for L in range(lv + 1):
                ws += [data.form(data.BY_ID[i]) for i in data.pool(L)[: (120 if L == lv else 200)]]
        return list(dict.fromkeys(ws))

    @rx.event
    def set_tab(self, t: str):
        self.tab = t
        if self.live:
            self._live_off()
            self.listening = ""
        if t == "voice" and not self.sents:
            return Tutor.new_sents
        if t == "cam" and not self.hand_w:
            self._new_char()
        return None

    @rx.event
    def on_load(self):
        if not self.msgs:
            hello = {"vi": "Chào bạn! Mình là cô giáo Thiên Thiên. Hôm nay bạn muốn nói chuyện về gì?", "en": "Hi! I'm Teacher Tiantian. What would you like to talk about today?",
                     "id": "Halo! Saya Guru Tiantian. Hari ini kamu mau mengobrol tentang apa?", "th": "สวัสดี! ครูชื่อเทียนเทียน วันนี้อยากคุยเรื่องอะไรดี?",
                     "fil": "Kumusta! Ako si Teacher Tiantian. Ano ang gusto mong pag-usapan ngayon?"}.get(self.lang, "Hi! I'm Teacher Tiantian. What would you like to talk about today?")
            self.msgs = [{"role": "ai", "zh": "你好！我是天天老師。今天你想聊什麼呢？", "py": "nǐ hǎo! wǒ shì Tiāntiān lǎoshī. jīntiān nǐ xiǎng liáo shénme ne?", "tr": hello, "fix": ""}]

    # ---------- trò chuyện ----------
    @rx.event
    def set_topic(self, k: str):
        self.topic = k

    @rx.event
    def set_msg(self, v: str):
        self.msg = v

    @rx.event
    def submit(self, form: dict | None = None):
        text = ((form or {}).get("msg") or self.msg).strip()
        self.msg = ""
        if text:
            return [rx.set_value("chatin", ""), Tutor.send_chat(text)]
        return None

    @rx.event(background=True)
    async def send_chat(self, text: str):
        async with self:
            self.msgs = self.msgs + [{"role": "me", "zh": text, "py": "", "tr": "", "fix": ""}]
            self.chat_busy, self.chat_err = True, ""
            hist = [{"role": "assistant" if m["role"] == "ai" else "user", "content": m["zh"]} for m in self.msgs][-16:]
            lv, lang, user = self._lv(), self.lang, self._user()
        system = (
            f"You are 天天老師, a friendly Mandarin teacher in Taiwan. The learner's level is TOCFL {ai.LEVEL_CEFR[lv]}. Reply in Traditional Chinese with Taiwan usage, "
            f"using vocabulary and sentence length suited to that level. Keep each reply to 1-3 sentences and end with a question. Talk about whatever the learner brings up and follow their lead. The learner may type pinyin (with or without tone marks or numbers) or mix in their own language: understand it, reply normally in characters, and in correction show how to write their message in Traditional Chinese characters; if they have no topic yet, ask them what they would like to talk about. "
            f"If the learner's last message has a mistake, give a short correction explained in {ai.LANG_NAME[lang]}; otherwise leave correction empty. "
            f'Answer only with JSON: {{"zh": "", "pinyin": "with tone marks", "translation": "in {ai.LANG_NAME[lang]}", "correction": ""}}.'
        )
        conv = [{"role": "user", "content": system + "\n\nConversation so far:\n" + "\n".join(("Learner: " if m["role"] == "user" else "Teacher: ") + m["content"] for m in hist) + "\n\nYour reply:"}]
        try:
            j = await ai.generate_json(conv, user=user, temperature=0.7)
            r = {"role": "ai", "zh": str(j.get("zh", "")), "py": str(j.get("pinyin", "")), "tr": str(j.get("translation", "")), "fix": str(j.get("correction", "") or "")}
            async with self:
                self.msgs = self.msgs + [r]
                ev = self._speak(r["zh"])
            yield rx.scroll_to("chat-end")
            yield ev
        except ai.AIError as e:
            async with self:
                self.chat_err = self._ai_err(e)
                self._live_off()
        finally:
            async with self:
                self.chat_busy = False
        yield rx.scroll_to("chat-end")

    # ---------- micro (dùng chung) ----------
    @rx.event
    def mic(self, where: str):
        if self.listening:
            return rx.call_script("window.tt.stopListen()")
        self.listening, self.mic_err = where, ""
        if where == "voice":
            self.heard, self.curve, self.aligned, self.v_score, self.v_issues, self.v_overall, self.v_py, self.v_err, self.v_auto = "", "", [], -1, [], "", "", "", ""
        return rx.call_script("window.tt.listen()", callback=Tutor.heard_cb)

    @rx.event
    def heard_cb(self, res: dict):
        where = self.listening
        self.listening = ""
        res = res if isinstance(res, dict) else {}
        heard = res.get("heard", "")
        if not heard:
            if res.get("err") in ("nosr", "not-allowed", "service-not-allowed", "start"):
                self.mic_err = self._tx("mic_no")
                self._live_off()
                return None
            if self.live and where in ("chat", "rp"):
                self.live_miss += 1
                if self.live_miss < 3:
                    return Tutor.live_listen
                self._live_off()
                self.mic_err = self._tx("live_quiet")
            return None
        self.live_miss = 0
        if self.live:
            self.live_phase = "think"
        if where == "dictate":  # đọc chính tả vào ô nhắn tin, người học xem lại rồi bấm gửi
            self.msg = (self.msg + " " + heard).strip() if self.msg else heard
            return [rx.set_value("chatin", self.msg), rx.set_value("rpin", self.msg)]
        if where == "chat":
            return Tutor.send_chat(heard)
        if where == "rp":
            return Tutor.rp_send(heard)
        if where == "voice":
            self.heard, self.curve = heard, res.get("path", "")
            sc = data.pron_score(self.target, heard)
            cls = {"ok": "cok", "tone": "ctone", "bad": "cno"}
            self.aligned = [{"c": x["c"], "ok": "1" if x["st"] == "ok" else "", "cls": cls[x["st"]], "py": x["py"]} for x in sc["items"]]
            self.v_score = sc["score"]
            self.v_auto = data.pron_notes(sc["items"], self.lang)
            c = self._queue_contrib("pron", self.target, {"heard": heard, "score": sc["score"], "items": [[x["c"], x["st"], x["got"]] for x in sc["items"]], "lang": self.lang})
            return [Tutor.voice_feedback, c] if c else Tutor.voice_feedback
        return None

    # ---------- nói chuyện trực tiếp ----------
    def _live_off(self):
        self.live, self.live_phase, self.live_miss = False, "", 0

    @rx.event
    def toggle_live(self, where: str):
        if self.live:
            self._live_off()
            self.listening = ""
            return rx.call_script("window.tt.stopListen(); window.tt.stop()")
        self.live, self.live_where, self.live_miss, self.mic_err = True, where, 0, ""
        return Tutor.live_listen

    @rx.event
    def live_listen(self):
        if not self.live:
            return None
        self.live_phase, self.listening = "listen", self.live_where
        return rx.call_script("window.tt.listen()", callback=Tutor.heard_cb)

    @rx.event
    def live_spoke(self, _r=None):
        if self.live:
            return Tutor.live_listen
        return None

    def _speak(self, zh: str):
        """Đọc câu trả lời; nếu đang nói chuyện trực tiếp thì đọc xong tự bật micro nghe tiếp."""
        if self.live:
            self.live_phase = "speak"
            return rx.call_script(f"window.tt.say({json.dumps(zh, ensure_ascii=False)})", callback=Tutor.live_spoke)
        return say_js(zh)

    # ---------- phát âm ----------
    @rx.event
    def new_sents(self):
        self.sents = data.example_sentences(self._lv(), self.lang, 6)
        if self.sents:
            self.pick_sent(0)

    @rx.event
    def pick_sent(self, i: int):
        s = self.sents[i]
        self.target, self.target_tr = s["zh"], s["tr"]
        self.heard, self.curve, self.aligned, self.v_score, self.v_issues, self.v_overall, self.v_py = "", "", [], -1, [], "", ""

    @rx.event
    def own_sent(self, v: str):
        if v.strip():
            self.target, self.target_tr = v.strip(), ""
            self.heard, self.aligned, self.v_score, self.v_issues, self.v_overall = "", [], -1, [], ""

    @rx.event(background=True)
    async def voice_feedback(self):
        async with self:
            target, heard, lang, user = self.target, self.heard, self.lang, self._user()
            self.v_busy, self.v_err = True, ""
        prompt = (
            f"You are a Mandarin pronunciation coach for a {ai.LANG_NAME[lang]} speaker. Target sentence: \"{target}\". Speech recognition heard: \"{heard}\". "
            f"Characters that did not match were probably mispronounced (often a wrong tone or initial). Give feedback in {ai.LANG_NAME[lang]}. "
            'Return only JSON: {"pinyin":"target pinyin with tone marks","issues":[{"char":"字","expected":"pinyin","likely":"what they probably said","tip":"short how-to fix"}],"overall":"one encouraging sentence with one concrete tip"}. At most 4 issues; empty list if everything matched.'
        )
        try:
            j = await ai.generate_json(prompt, user=user)
            async with self:
                self.v_py = str(j.get("pinyin", ""))
                self.v_issues = [{k: str(x.get(k, "")) for k in ("char", "expected", "likely", "tip")} for x in j.get("issues", [])]
                self.v_overall = str(j.get("overall", ""))
        except ai.AIError as e:
            async with self:
                self.v_err = self._ai_err(e)
        finally:
            async with self:
                self.v_busy = False

    # ---------- truyện ----------
    @rx.event
    def set_sub(self, v: str):
        self.sub = v

    @rx.event(background=True)
    async def gen_story(self):
        async with self:
            kw = self._known()
            random.shuffle(kw)
            lv, lang, user = self._lv(), self.lang, self._user()
            self.st_busy, self.st_err = True, ""
        n = [50, 90, 140, 220, 320, 420, 500][lv]
        prompt = (
            f"Write a short, interesting story in Traditional Chinese (Taiwan usage) for a TOCFL {ai.LEVEL_CEFR[lv]} learner, set in everyday life in Taiwan. "
            f"Use ONLY words from this list, plus exactly 3 new words suited to the level: {'、'.join(kw[:300])}. Length: about {n} characters, 5-8 sentences. "
            f"Translate into {ai.LANG_NAME[lang]}. Return only JSON: "
            '{"title":"中文標題","sentences":[{"zh":"","pinyin":"","tr":""}],"new":[{"w":"","pinyin":"","mean":""}],"questions":[{"q":"question in '
            + ai.LANG_NAME[lang] + '","options":["","","",""],"answer":0}]} with 3 questions.'
        )
        try:
            j = await ai.generate_json(prompt, user=user, smart=True, temperature=0.8)
            async with self:
                self.st_title = str(j.get("title", ""))
                self.st_lines = [{"zh": str(x.get("zh", "")), "py": str(x.get("pinyin", "")), "tr": str(x.get("tr", ""))} for x in j.get("sentences", [])]
                self.st_new = [{"w": str(x.get("w", "")), "py": str(x.get("pinyin", "")), "m": str(x.get("mean", ""))} for x in j.get("new", [])]
                qs = j.get("questions", [])
                self.st_qs = [{"q": str(q.get("q", "")), "a": str(q.get("answer", 0))} for q in qs]
                self.st_opts = [[str(o) for o in q.get("options", [])] for q in qs]
                self.st_pick = [-1] * len(qs)
        except ai.AIError as e:
            async with self:
                self.st_err = self._ai_err(e)
        finally:
            async with self:
                self.st_busy = False

    @rx.event
    def st_answer(self, qi: int, j: int):
        p = list(self.st_pick)
        if p[qi] < 0:
            p[qi] = j
        self.st_pick = p

    # ---------- nhập vai ----------
    @rx.event
    def pick_scen(self, k: str):
        self.scen, self.rp, self.rp_eval, self.rp_fix, self.rp_phr, self.rp_err = k, [], {}, [], [], ""
        return Tutor.rp_turn

    @rx.event
    def rp_back(self):
        self.scen = ""
        if self.live:
            self._live_off()
            self.listening = ""
            return rx.call_script("window.tt.stopListen(); window.tt.stop()")

    @rx.event
    def rp_submit(self, form: dict | None = None):
        text = ((form or {}).get("msg") or self.msg).strip()
        self.msg = ""
        if text:
            return [rx.set_value("rpin", ""), Tutor.rp_send(text)]
        return None

    @rx.event
    def rp_send(self, text: str):
        self.rp = self.rp + [{"role": "me", "zh": text, "py": "", "tr": "", "fix": ""}]
        return Tutor.rp_turn

    @rx.event(background=True)
    async def rp_turn(self):
        async with self:
            role, lv, lang, user = SCEN_ROLE.get(self.scen, ""), self._lv(), self.lang, self._user()
            hist = list(self.rp)
            self.rp_busy, self.rp_err = True, ""
        sys = (
            f"Role-play. You are {role} in Taiwan. The learner (TOCFL {ai.LEVEL_CEFR[lv]}) is the customer, patient, tenant or candidate. "
            f"Speak natural Taiwan Mandarin in Traditional Chinese at their level, 1-2 short sentences, stay in role, move the situation forward and ask them something. "
            f'If this is the start, open the scene. Return only JSON: {{"zh":"","pinyin":"","translation":"in {ai.LANG_NAME[lang]}"}}.'
        )
        body = ("Conversation so far:\n" + "\n".join(("Learner: " if m["role"] == "me" else "You: ") + m["zh"] for m in hist) + "\n\nYour next line:") if hist else "Start the scene."
        try:
            j = await ai.generate_json(sys + "\n\n" + body, user=user, temperature=0.8)
            r = {"role": "ai", "zh": str(j.get("zh", "")), "py": str(j.get("pinyin", "")), "tr": str(j.get("translation", "")), "fix": ""}
            async with self:
                self.rp = self.rp + [r]
                ev = self._speak(r["zh"])
            yield rx.scroll_to("rp-end")
            yield ev
        except ai.AIError as e:
            async with self:
                self.rp_err = self._ai_err(e)
                self._live_off()
        finally:
            async with self:
                self.rp_busy = False

    @rx.event(background=True)
    async def rp_end(self):
        async with self:
            said = [m["zh"] for m in self.rp if m["role"] == "me"]
            scen, lang, user = SCEN_ROLE.get(self.scen, ""), self.lang, self._user()
            self.rp_busy, self.rp_err = True, ""
            stop_live = self.live
            self._live_off()
            self.listening = ""
        if stop_live:
            yield rx.call_script("window.tt.stopListen(); window.tt.stop()")
        prompt = (
            f"A {ai.LANG_NAME[lang]}-speaking learner of Mandarin did a role-play with {scen}. Their lines: {json.dumps(said, ensure_ascii=False)}. Evaluate in {ai.LANG_NAME[lang]}. "
            'Return only JSON: {"score":0,"good":["strength"],"fixes":[{"wrong":"their line","right":"natural Taiwan Mandarin","why":"short"}],"phrases":["useful phrase in Chinese"]} with score 0-100.'
        )
        try:
            j = await ai.generate_json(prompt, user=user, smart=True)
            async with self:
                self.rp_eval = {"score": str(j.get("score", "")), "good": "\n".join("✓ " + str(x) for x in j.get("good", []))}
                self.rp_fix = [{k: str(f.get(k, "")) for k in ("wrong", "right", "why")} for f in j.get("fixes", [])]
                self.rp_phr = [str(p) for p in j.get("phrases", [])]
        except ai.AIError as e:
            async with self:
                self.rp_err = self._ai_err(e)
        finally:
            async with self:
                self.rp_busy = False

    # ---------- camera ----------
    @rx.event
    def set_cam(self, v: str):
        self.cam = v
        if v == "hand" and not self.hand_w:
            self._new_char()

    def _new_char(self):
        lv = self._lv()
        ones = [data.BY_ID[i] for i in data.pool(lv) if len(data.form(data.BY_ID[i])) == 1]
        w = random.choice(ones or [data.BY_ID[data.pool(0)[0]]])
        self.hand_w = data.word_row(w, self.lang)
        self.hand_res = {}

    @rx.event
    def new_char(self):
        self._new_char()
        return rx.call_script("window.tt.padClear('pad')")

    @rx.event
    async def upload(self, files: list[rx.UploadFile]):
        if not files:
            return
        f = files[0]
        raw = await f.read()
        mt = f.content_type or "image/jpeg"
        if not mt.startswith("image/"):
            mt = "image/jpeg"
        self.img_url = f"data:{mt};base64," + base64.b64encode(raw[:6_000_000]).decode()
        self.c_sum, self.c_lines, self.c_words, self.c_added, self.c_err = "", [], [], [], ""
        self._img = (raw[:6_000_000], mt)
        return Tutor.read_photo

    _img: tuple = ()

    @rx.event(background=True)
    async def read_photo(self):
        async with self:
            img, lang, user = self._img, self.lang, self._user()
            self.c_busy = True
        prompt = (
            f"Read every piece of Chinese text in this photo (a menu, sign, notice or page in Taiwan). Explain it for a learner who speaks {ai.LANG_NAME[lang]}. "
            f'Return only JSON: {{"summary":"what this is and what it says, in {ai.LANG_NAME[lang]}, 1-2 sentences","lines":[{{"zh":"","pinyin":"","tr":""}}],"words":[{{"w":"word in Traditional Chinese","pinyin":"","mean":"in {ai.LANG_NAME[lang]}"}}]}} '
            "with at most 12 lines and the 8 most useful words. If there is no Chinese text, say so in summary and leave the lists empty."
        )
        try:
            j = await ai.generate_json(prompt, user=user, images=[img], smart=True)
            async with self:
                self.c_sum = str(j.get("summary", ""))
                self.c_lines = [{"zh": str(x.get("zh", "")), "py": str(x.get("pinyin", "")), "tr": str(x.get("tr", ""))} for x in j.get("lines", [])]
                self.c_words = [{"w": str(x.get("w", "")), "py": str(x.get("pinyin", "")), "m": str(x.get("mean", ""))} for x in j.get("words", [])]
        except ai.AIError as e:
            async with self:
                self.c_err = self._ai_err(e)
        finally:
            async with self:
                self.c_busy = False

    @rx.event
    def add_review(self, word: str):
        st = self._ch()
        if "lv" not in st:
            st["lv"], st["pace"] = self._lv(), 20
        W = st.setdefault("W", {})
        hit = next((w for w in data.WORDS if word in w[1].split("/") or word == data.form(w)), None)
        if hit and str(hit[0]) not in W:
            W[str(hit[0])] = [0, day_no(today()), 0]
        else:
            my = st.setdefault("my", [])
            if word not in my:
                my.append(word)
        self._save_ch(st)
        self.c_added = self.c_added + [word]

    @rx.event
    def check_hand(self):
        return rx.call_script("window.tt.padData('pad')", callback=Tutor.hand_cb)

    @rx.event
    def hand_cb(self, url: str):
        if not url or "," not in url:
            return None
        self._img = (base64.b64decode(url.split(",", 1)[1]), "image/png")
        self.hand_res = {}
        return Tutor.judge_hand

    @rx.event(background=True)
    async def judge_hand(self):
        async with self:
            img, w, lang, user = self._img, dict(self.hand_w), self.lang, self._user()
            self.c_busy, self.c_err = True, ""
        prompt = (
            f"A {ai.LANG_NAME[lang]}-speaking learner tried to handwrite the Traditional Chinese character \"{w['f']}\" ({w['py']}) in this image. Judge it like a patient teacher. "
            f'Return only JSON: {{"recognized":"the character it looks like","correct":true,"score":0,"feedback":"2-3 sentences in {ai.LANG_NAME[lang]} about shape, proportion and missing or extra strokes","strokes":"stroke order tip in {ai.LANG_NAME[lang]}"}} with score 0-100.'
        )
        try:
            j = await ai.generate_json(prompt, user=user, images=[img], smart=True)
            async with self:
                self.hand_res = {"rec": str(j.get("recognized", "?")), "ok": "1" if j.get("correct") else "", "score": str(j.get("score", "")), "fb": str(j.get("feedback", "")), "strokes": str(j.get("strokes", ""))}
        except ai.AIError as e:
            async with self:
                self.c_err = self._ai_err(e)
        finally:
            async with self:
                self.c_busy = False

    # ---------- chấm bài viết ----------
    @rx.event
    def set_band(self, b: str):
        self.band, self.task_i, self.w_res, self.w_fix = b, 0, {}, []

    @rx.event
    def set_task(self, i: int):
        self.task_i, self.w_res, self.w_fix = i, {}, []

    @rx.event
    def set_essay(self, v: str):
        self.essay = v

    @rx.event(background=True)
    async def grade(self):
        async with self:
            text, band, t, lang, user = self.essay.strip(), self.band, self.task, self.lang, self._user()
            if not text:
                self.w_err = self._tx("write_empty")
                return
            self.w_busy, self.w_err, self.w_res, self.w_fix = True, "", {}, []
        prompt = (
            f'You are a TOCFL Writing examiner. Band {band} task: "{t["zh"]}" (minimum {t["n"]} characters). Learner\'s text:\n"""{text[:3000]}"""\n'
            f"Score it fairly and give feedback in {ai.LANG_NAME[lang]}. Return only JSON: "
            '{"scores":{"task":0,"vocabulary":0,"grammar":0,"coherence":0},"level":"estimated CEFR level e.g. A2","summary":"2 sentences","corrected":"the full text rewritten as natural Taiwan Mandarin in Traditional Chinese, keeping the learner\'s ideas","fixes":[{"wrong":"","right":"","why":""}]} '
            "with each score 0-5 and at most 8 fixes."
        )
        try:
            j = await ai.generate_json(prompt, user=user, smart=True, temperature=0.3)
            sc = j.get("scores", {}) or {}
            vals = {k: max(0, min(5, int(float(sc.get(k, 0) or 0)))) for k in ("task", "vocabulary", "grammar", "coherence")}
            async with self:
                self.w_res = {"level": str(j.get("level", "")), "total": str(sum(vals.values())), "sum": str(j.get("summary", "")), "corr": str(j.get("corrected", "")),
                              **{k: str(v * 20) for k, v in vals.items()}}
                self.w_fix = [{k: str(f.get(k, "")) for k in ("wrong", "right", "why")} for f in j.get("fixes", [])]
        except (ai.AIError, ValueError, TypeError) as e:
            async with self:
                self.w_err = self._ai_err(e)
        finally:
            async with self:
                self.w_busy = False


# ======================= giao diện =======================
TABS = [("chat", "tab_chat", "chat-circle-dots"), ("voice", "tab_voice", "waveform"), ("write", "tab_write", "pen-nib")]


def bubble(m: dict) -> rx.Component:
    return rx.el.div(
        rx.cond(m["role"] == "ai", rx.el.img(src="/bear.svg", alt="", class_name="bub-av")),
        rx.el.div(m["zh"], class_name="zh"),
        rx.cond(m["py"] != "", rx.el.div(m["py"], class_name="py")),
        rx.cond(m["tr"] != "", rx.el.div(m["tr"], class_name="tr")),
        rx.cond(m["fix"] != "", rx.el.div(ph("pencil-simple-line"), " ", m["fix"], class_name="fix")),
        rx.cond(m["role"] == "ai", rx.el.button(ph("speaker-high"), " ", class_name="btn-ghost", on_click=say_js(m["zh"]), style={"padding": "2px 6px", "margin_top": "4px", "color": "var(--zhu)"})),
        class_name=rx.cond(m["role"] == "me", "bub me", "bub ai"),
    )


def mic_btn(where: str) -> rx.Component:
    return rx.el.button(ph("microphone"), class_name=rx.cond(Tutor.listening == where, "mic on", "mic"), on_click=Tutor.mic(where), type="button", aria_label="Mic")


def live_bar(where: str) -> rx.Component:
    """Thanh nói chuyện trực tiếp: một nút bật/tắt và trạng thái nghe, nghĩ, nói."""
    on = Tutor.live & (Tutor.live_where == where)
    phase = rx.match(Tutor.live_phase, ("listen", S.t["live_listen"]), ("think", S.t["live_think"]), ("speak", S.t["live_speak"]), "")
    return rx.el.div(
        rx.el.button(
            ph(rx.cond(on, "phone-disconnect", "phone-call")),
            rx.cond(on, S.t["live_off"], S.t["live_on"]),
            class_name=rx.cond(on, "livebtn on", "livebtn"), on_click=Tutor.toggle_live(where), type="button",
        ),
        rx.cond(
            on,
            rx.el.div(
                rx.el.span(class_name=rx.cond(Tutor.live_phase == "listen", "orb listen", rx.cond(Tutor.live_phase == "speak", "orb speak", "orb"))),
                rx.el.div(rx.el.b(phase), rx.cond(Tutor.live_phase == "listen", rx.el.div(rx.el.span(id="tt-live", class_name="zh")))),
                class_name="livestat", aria_live="polite",
            ),
            rx.el.span(S.t["live_hint"], class_name="muted livehint"),
        ),
        class_name="livebar",
    )


def voice_mode() -> rx.Component:
    """Chế độ nói chuyện bằng giọng nói toàn khung (giống Gemini Live): quả cầu đổi theo trạng thái nghe, nghĩ, nói."""
    phase = rx.match(Tutor.live_phase, ("listen", S.t["live_listen"]), ("think", S.t["live_think"]), ("speak", S.t["live_speak"]), "")
    return rx.el.div(
        rx.el.div(
            rx.el.div(class_name=rx.match(Tutor.live_phase, ("listen", "vorb listen"), ("speak", "vorb speak"), ("think", "vorb think"), "vorb")),
            rx.el.p(phase, class_name="vstate", aria_live="polite"),
            rx.cond(Tutor.live_phase == "listen",
                    rx.el.p(rx.el.span(id="tt-live", class_name="zh"), class_name="vheard"),
                    rx.cond(Tutor.last_me != "", rx.el.p(Tutor.last_me, class_name="vheard zh"))),
            rx.cond(Tutor.last_ai["zh"] != "", rx.el.div(
                rx.el.div(Tutor.last_ai["zh"], class_name="zh vzh"),
                rx.el.div(Tutor.last_ai["py"], class_name="vpy"),
                rx.el.div(Tutor.last_ai["tr"], class_name="vtr"),
                class_name="vreply",
            )),
            class_name="vbody",
        ),
        rx.el.div(
            rx.el.button(ph("chat-circle-text"), S.t["v_text"], class_name="vbtn", on_click=Tutor.toggle_live("chat"), type="button"),
            rx.el.button(ph("x", 22), class_name="vend", on_click=Tutor.toggle_live("chat"), type="button", aria_label=S.t["live_off"], title=S.t["live_off"]),
            class_name="vbar",
        ),
        class_name="voice-mode",
    )


def chat_view() -> rx.Component:
    """Trò chuyện tự do như ứng dụng Gemini: nhắn tin hoặc bật chế độ giọng nói, người học tự chọn chủ đề."""
    composer = rx.el.form(
        rx.el.input(id="chatin", name="msg", on_change=Tutor.set_msg, placeholder=S.t["msg_ph"], class_name="cinput zh", aria_label=S.t["msg_ph"], auto_complete="off"),
        rx.el.button(ph("microphone", 20), class_name=rx.cond(Tutor.listening == "dictate", "cbtn on", "cbtn"), on_click=Tutor.mic("dictate"), type="button",
                     aria_label=S.t["v_dictate"], title=S.t["v_dictate"]),
        rx.cond(
            Tutor.msg != "",
            rx.el.button(ph("paper-plane-right", 20), class_name="cbtn send", type="submit", aria_label=S.t["send"], title=S.t["send"]),
            rx.el.button(ph("waveform", 20), class_name="cbtn live", on_click=Tutor.toggle_live("chat"), type="button", aria_label=S.t["live_on"], title=S.t["live_on"]),
        ),
        on_submit=Tutor.submit, class_name="composer",
    )
    return rx.el.section(
        rx.cond(
            Tutor.live & (Tutor.live_where == "chat"),
            voice_mode(),
            rx.el.div(
                rx.el.div(rx.foreach(Tutor.msgs, bubble), busy(Tutor.chat_busy), err_text(Tutor.chat_err), rx.el.div(id="chat-end"), class_name="msgs"),
                rx.cond(Tutor.listening == "dictate", rx.el.p(rx.el.span(id="tt-live", class_name="zh"), class_name="muted dict-live")),
                err_text(Tutor.mic_err),
                composer,
                rx.el.p(S.t["v_hint"], class_name="muted chint"),
            ),
        ),
        class_name="card chat-solo",
    )


def voice_view() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.h3(S.t["pick_sent"], class_name="h3 mb-2"),
            rx.foreach(Tutor.sents, lambda s, i: rx.el.button(s["zh"], class_name=rx.cond(Tutor.target == s["zh"], "opt zh good", "opt zh"), on_click=Tutor.pick_sent(i), style={"width": "100%", "margin_bottom": "8px"})),
            rx.el.button(ph("shuffle"), S.t["new_set"], class_name="btn-2", on_click=Tutor.new_sents),
            rx.el.p(S.t["own_sent"], class_name="muted mt-2"),
            rx.el.input(on_blur=Tutor.own_sent, class_name="input zh", placeholder="我想去夜市吃東西。"),
            class_name="card",
        ),
        rx.el.div(
            rx.el.div(Tutor.target, class_name="zh", style={"font_size": "32px", "line_height": "1.5"}),
            rx.el.p(Tutor.target_tr, class_name="muted"),
            rx.el.div(
                rx.el.button(ph("speaker-high"), S.t["listen"], class_name="btn-2", on_click=say_js(Tutor.target)),
                rx.el.button(ph("microphone"), rx.cond(Tutor.listening == "voice", S.t["stop"], S.t["read_aloud"]), class_name="btn", on_click=Tutor.mic("voice")),
                class_name="row",
            ),
            rx.cond(Tutor.listening == "voice", rx.el.p(rx.el.span(id="tt-live", class_name="zh", style={"font_size": "22px"}), class_name="mt-2")),
            err_text(Tutor.mic_err),
            rx.cond(
                Tutor.v_score >= 0,
                rx.el.div(
                    rx.el.p(S.t["heard"] + ": ", rx.el.span(Tutor.heard, class_name="zh"), class_name="muted"),
                    rx.el.div(rx.foreach(Tutor.aligned, lambda a: rx.el.span(a["c"], class_name=a["cls"], title=a["py"])), class_name="zh", style={"font_size": "34px", "letter_spacing": "0.06em"}),
                    rx.el.p(S.t["accuracy"] + ": ", rx.el.b(Tutor.v_score.to_string() + "%", style={"font_size": "22px"})),
                    rx.el.p(rx.el.span("● ", style={"color": "var(--jade)"}), S.t["pr_ok"], rx.el.span("   ● ", style={"color": "#b07a22"}), S.t["pr_tone"], rx.el.span("   ● ", style={"color": "var(--red)"}), S.t["pr_bad"], class_name="muted", style={"font_size": "13px"}),
                    rx.cond(Tutor.v_auto != "", rx.el.p(Tutor.v_auto, style={"font_size": "14px"})),
                    rx.el.h4(S.t["curve"]),
                    rx.cond(Tutor.curve != "", rx.html(rx.Var.create('<svg viewBox="0 0 600 120" class="curve"><path d="M10 20H590M10 65H590M10 110H590" stroke="#e4d8c6"/><path d="') + Tutor.curve + '" fill="none" stroke="#6e7dca" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'), rx.el.p(S.t["curve_no"], class_name="muted")),
                    busy(Tutor.v_busy), err_text(Tutor.v_err),
                    rx.cond(Tutor.v_overall != "", rx.el.div(
                        rx.el.h4(S.t["coach_notes"]),
                        rx.el.p(Tutor.v_py, style={"color": "var(--zhu)"}),
                        rx.foreach(Tutor.v_issues, lambda x: rx.el.p(rx.el.b(x["char"], class_name="zh", style={"font_size": "20px"}), " " + x["expected"] + " → " + x["likely"] + " · " + x["tip"])),
                        rx.el.p(Tutor.v_overall),
                    )),
                    class_name="mt-2",
                ),
            ),
            class_name="card",
        ),
        class_name="grid-2",
    )


def qopt(qi, o, j):
    p = Tutor.st_pick[qi]
    a = Tutor.st_qs[qi]["a"]
    cls = rx.cond(p >= 0, rx.cond(j.to_string() == a, "opt good", rx.cond(j == p, "opt bad", "opt")), "opt")
    return rx.el.button(o, class_name=cls, on_click=Tutor.st_answer(qi, j), disabled=p >= 0)


def story_view() -> rx.Component:
    story = rx.el.div(
        rx.el.p(Tutor.known_n.to_string() + " " + S.t["known_n"], class_name="muted"),
        rx.el.button(ph("sparkle"), S.t["gen_story"], class_name="btn", on_click=Tutor.gen_story, disabled=Tutor.st_busy),
        busy(Tutor.st_busy), err_text(Tutor.st_err),
        rx.cond(Tutor.st_lines.length() > 0, rx.el.div(
            rx.el.h2(Tutor.st_title, class_name="h2 mt-2"),
            rx.foreach(Tutor.st_lines, lambda s: rx.el.div(rx.el.div(rx.el.div(s["zh"], class_name="zh"), rx.el.div(s["py"], class_name="muted"), rx.el.div(s["tr"], class_name="tr"), style={"flex": "1"}), spk(s["zh"]), class_name="line")),
            rx.el.h3(S.t["new_words"], class_name="h3 mt-2 mb-2"),
            rx.el.div(rx.foreach(Tutor.st_new, lambda w: rx.el.button(rx.el.span(w["w"], class_name="zh", style={"font_size": "18px"}), rx.el.small(w["py"] + " · " + w["m"], class_name="muted"), class_name="chip", on_click=say_js(w["w"]))), class_name="row"),
            rx.el.h3(S.t["questions"], class_name="h3 mt-2 mb-2"),
            rx.foreach(Tutor.st_qs, lambda q, qi: rx.el.div(rx.el.p(q["q"], style={"font_weight": "500"}), rx.el.div(rx.foreach(Tutor.st_opts[qi], lambda o, j: qopt(qi, o, j)), class_name="opts"), class_name="mb-2")),
        )),
        class_name="card",
    )
    rp_room = rx.el.div(
        rx.el.div(rx.el.button(ph("arrow-left"), class_name="btn-ghost", on_click=Tutor.rp_back), rx.el.b(Tutor.scen_name, style={"flex": "1"}), rx.el.button(S.t["end_rp"], class_name="btn-2", on_click=Tutor.rp_end, disabled=Tutor.rp_busy), class_name="row", style={"padding": "12px 14px", "border_bottom": "1px solid var(--line)"}),
        live_bar("rp"),
        rx.el.div(rx.foreach(Tutor.rp, bubble), busy(Tutor.rp_busy), err_text(Tutor.rp_err), rx.el.div(id="rp-end"), class_name="msgs"),
        rx.el.form(mic_btn("rp"), rx.el.input(id="rpin", name="msg", on_change=Tutor.set_msg, placeholder=S.t["msg_ph"], class_name="input zh", auto_complete="off"), rx.el.button(S.t["send"], class_name="btn", type="submit"), on_submit=Tutor.rp_submit, class_name="ask"),
        rx.cond((Tutor.listening == "rp") & ~Tutor.live, rx.el.p(rx.el.span(id="tt-live", class_name="zh"), class_name="muted", style={"padding": "0 14px 12px"})),
        rx.cond(Tutor.rp_eval.contains("score"), rx.el.div(
            rx.el.p(S.t["score"] + ": ", rx.el.b(Tutor.rp_eval["score"], style={"font_size": "24px"}), "/100"),
            rx.el.p(Tutor.rp_eval["good"], style={"white_space": "pre-wrap"}),
            rx.foreach(Tutor.rp_fix, lambda f: rx.el.p(rx.el.s(f["wrong"], class_name="zh"), " → ", rx.el.b(f["right"], class_name="zh"), rx.el.br(), rx.el.small(f["why"], class_name="muted"))),
            rx.el.div(rx.foreach(Tutor.rp_phr, lambda p: rx.el.button(p, class_name="chip zh", on_click=say_js(p))), class_name="row"),
            style={"padding": "14px", "border_top": "1px solid var(--line)"},
        )),
        class_name="card", style={"padding": "0"},
    )
    rp = rx.cond(
        Tutor.scen != "",
        rp_room,
        rx.el.div(rx.el.h3(S.t["scen"], class_name="h3 mb-2"),
                  rx.el.div(rx.foreach(Tutor.scens, lambda s: rx.el.button(rx.el.div(ph(s["icon"], 34), style={"color": "var(--zhu)"}), rx.el.div(s["t"], style={"font_weight": "600", "margin_top": "8px"}), class_name="card-flat", style={"cursor": "pointer", "text_align": "left"}, on_click=Tutor.pick_scen(s["k"]))), class_name="grid-3"),
                  class_name="card"),
    )
    return rx.el.div(
        rx.el.div(rx.el.button(S.t["st_tab"], class_name=rx.cond(Tutor.sub == "st", "chip on", "chip"), on_click=Tutor.set_sub("st")), rx.el.button(S.t["rp_tab"], class_name=rx.cond(Tutor.sub == "rp", "chip on", "chip"), on_click=Tutor.set_sub("rp")), class_name="row mb-2"),
        rx.cond(Tutor.sub == "st", story, rp),
    )


def cam_view() -> rx.Component:
    photo = rx.el.div(
        rx.upload.root(
            rx.el.div(ph("camera", 40), rx.el.p(S.t["drop"], class_name="muted"), class_name="drop"),
            id="photo", accept={"image/*": [".png", ".jpg", ".jpeg", ".webp", ".heic"]}, max_files=1, multiple=False,
            on_drop=Tutor.upload(rx.upload_files(upload_id="photo")),
        ),
        rx.el.div(
            rx.cond(Tutor.img_url != "", rx.el.img(src=Tutor.img_url, style={"max_width": "100%", "border_radius": "14px"})),
            rx.el.div(
                busy(Tutor.c_busy), err_text(Tutor.c_err),
                rx.cond(Tutor.c_sum != "", rx.el.p(Tutor.c_sum, class_name="lead")),
                rx.foreach(Tutor.c_lines, lambda s: rx.el.div(rx.el.div(rx.el.div(s["zh"], class_name="zh"), rx.el.div(s["py"], class_name="muted"), rx.el.div(s["tr"], class_name="tr"), style={"flex": "1"}), spk(s["zh"]), class_name="line")),
                rx.cond(Tutor.c_words.length() > 0, rx.el.h3(S.t["new_words"], class_name="h3 mt-2 mb-2")),
                rx.foreach(Tutor.c_words, lambda w: rx.el.div(
                    rx.el.button(w["w"], class_name="chip zh", style={"font_size": "18px"}, on_click=say_js(w["w"])), rx.el.small(w["py"] + " · " + w["m"], style={"flex": "1"}),
                    rx.cond(Tutor.c_added.contains(w["w"]), rx.el.span("✓ ", S.t["added"], class_name="ok-t"), rx.el.button("+ ", S.t["add_rev"], class_name="chip", on_click=Tutor.add_review(w["w"]))),
                    class_name="row", style={"margin_bottom": "8px"})),
            ),
            class_name="grid-2 mt-2",
        ),
        class_name="card",
    )
    w, r = Tutor.hand_w, Tutor.hand_res
    hand = rx.el.div(
        rx.el.div(
            rx.el.p(S.t["write_this"], class_name="muted"),
            rx.el.p(rx.el.b(w["m"], style={"font_size": "22px"}), "  ·  ", rx.el.span(w["py"], style={"color": "var(--zhu)"})),
            rx.el.canvas(id="pad", width="320", height="320", class_name="pad", on_mount=rx.call_script("window.tt.pad('pad')")),
            rx.el.div(rx.el.button(S.t["clear"], class_name="btn-2", on_click=rx.call_script("window.tt.padClear('pad')")), rx.el.button(S.t["other_char"], class_name="btn-2", on_click=Tutor.new_char), rx.el.button(ph("sparkle"), S.t["check_hand"], class_name="btn", on_click=Tutor.check_hand, disabled=Tutor.c_busy), class_name="row mt-2"),
            class_name="card",
        ),
        rx.el.div(
            busy(Tutor.c_busy), err_text(Tutor.c_err),
            rx.cond(r.contains("rec"), rx.el.div(
                rx.el.div(r["rec"], class_name="zh", style={"font_size": "80px", "line_height": "1.1"}),
                rx.el.p(rx.cond(r["ok"] == "1", rx.el.b("✓", class_name="ok-t"), rx.el.b("✗", class_name="err")), "  " , S.t["score"] + ": ", rx.el.b(r["score"]), "/100", style={"font_size": "18px"}),
                rx.el.p(r["fb"]), rx.el.p(r["strokes"], class_name="muted"),
                rx.el.p(S.t["write_this"] + ": ", rx.el.span(w["f"], class_name="zh", style={"font_size": "40px"})),
            )),
            class_name="card",
        ),
        class_name="grid-2",
    )
    return rx.el.div(
        rx.el.div(rx.el.button(ph("camera"), S.t["photo"], class_name=rx.cond(Tutor.cam == "photo", "chip on", "chip"), on_click=Tutor.set_cam("photo")), rx.el.button(ph("pencil-simple"), S.t["hand"], class_name=rx.cond(Tutor.cam == "hand", "chip on", "chip"), on_click=Tutor.set_cam("hand")), class_name="row mb-2"),
        rx.cond(Tutor.cam == "photo", photo, hand),
    )


def write_view() -> rx.Component:
    t, r = Tutor.task, Tutor.w_res
    crit = [("task", "c_task"), ("vocabulary", "c_vocab"), ("grammar", "c_gram"), ("coherence", "c_coh")]
    return rx.el.div(
        rx.el.div(
            rx.el.div(*[rx.el.button("Band " + b, class_name=rx.cond(Tutor.band == b, "chip on", "chip"), on_click=Tutor.set_band(b)) for b in "ABC"], class_name="row mb-2"),
            rx.el.div(rx.foreach(Tutor.tasks, lambda x, i: rx.el.button((i + 1).to_string(), class_name=rx.cond(Tutor.task_i == i, "chip on", "chip"), on_click=Tutor.set_task(i))), class_name="row"),
            rx.el.h3(S.t["task"], class_name="h3 mt-2"),
            rx.el.p(t["zh"], class_name="zh", style={"font_size": "24px", "margin": "6px 0"}),
            rx.el.p(t["tr"] + " · ≥ " + t["n"] + " ", S.t["chars"], class_name="muted"),
            rx.el.textarea(id="essay", on_change=Tutor.set_essay.debounce(400), class_name="input", rows=10),
            rx.el.div(rx.el.span(Tutor.essay_n.to_string() + " / " + t["n"] + " ", S.t["chars"], class_name="muted", style={"flex": "1"}), rx.el.button(ph("sparkle"), S.t["grade"], class_name="btn", on_click=Tutor.grade, disabled=Tutor.w_busy), class_name="row mt-1"),
            class_name="card",
        ),
        rx.el.div(
            busy(Tutor.w_busy), err_text(Tutor.w_err),
            rx.cond(r.contains("total"), rx.el.div(
                rx.el.p(S.t["band_est"] + ": ", rx.el.b(r["level"], style={"font_size": "24px"}), "  ·  " + r["total"] + "/20"),
                rx.el.div(*[rx.el.div(rx.el.small(S.t[k2]), rx.el.div(rx.el.i(style={"width": r[k] + "%"}), class_name="bar")) for k, k2 in crit], class_name="sc4"),
                rx.el.p(r["sum"], class_name="mt-2"),
                rx.el.h3(S.t["fixes"], class_name="h3 mt-2 mb-2"),
                rx.foreach(Tutor.w_fix, lambda f: rx.el.p(rx.el.s(f["wrong"], class_name="zh"), " → ", rx.el.b(f["right"], class_name="zh"), rx.el.br(), rx.el.small(f["why"], class_name="muted"))),
                rx.el.h3(S.t["corrected"], class_name="h3 mt-2 mb-2"),
                rx.el.div(r["corr"], class_name="passage"),
            )),
            class_name="card",
        ),
        class_name="grid-2",
    )


LEADS = {"chat": "chat_lead", "voice": "voice_lead", "story": "story_lead", "cam": "cam_lead", "write": "write_lead"}


def tutor_page() -> rx.Component:
    return shell(
        rx.el.div(rx.el.span("師", class_name="seal", style={"width": "54px", "height": "54px", "font_size": "30px", "background": "var(--dai)"}),
                  rx.el.div(rx.el.h1(S.t["tutor_t"], class_name="h2"), rx.el.p(rx.match(Tutor.tab, *[(k, S.t[v]) for k, v in LEADS.items()], ""), class_name="muted", style={"margin": "4px 0 0"})), class_name="row mb-2"),
        rx.el.div(*[rx.el.button(ph(ic), S.t[k], class_name=rx.cond(Tutor.tab == t, "ttab on", "ttab"), on_click=Tutor.set_tab(t)) for t, k, ic in TABS], class_name="ttabs"),
        rx.match(Tutor.tab, ("chat", chat_view()), ("voice", voice_view()), ("write", write_view()), chat_view()),
    )
