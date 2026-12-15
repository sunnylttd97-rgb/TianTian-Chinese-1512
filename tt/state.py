"""Trạng thái chung: ngôn ngữ, tiến độ lưu trong trình duyệt, trang chủ, bài học, từ điển."""

from __future__ import annotations

import base64
import datetime as dt
import json
import random
import re

import reflex as rx

import time

from . import ai, cloud, data, hwr
from .i18n import T


def today() -> str:
    return dt.date.today().isoformat()


def day_no(s: str) -> int:
    return dt.date.fromisoformat(s).toordinal()


class S(rx.State):
    """Gốc: ngôn ngữ và tiến độ học (lưu ở localStorage của trình duyệt)."""

    lang: str = rx.LocalStorage("vi", name="tt_lang", sync=True)
    cur_lv: str = rx.LocalStorage("0", name="tt_lv", sync=True)
    done_raw: str = rx.LocalStorage("[]", name="tt_done", sync=True)
    ch_raw: str = rx.LocalStorage("{}", name="tt_ch", sync=True)
    place_raw: str = rx.LocalStorage("", name="tt_place", sync=True)

    onb: str = rx.LocalStorage("", name="tt_onb", sync=True)
    contrib: str = rx.LocalStorage("", name="tt_contrib", sync=True)  # "1" = đồng ý góp dữ liệu để cải thiện AI  # "1" khi đã xem hướng dẫn lần đầu
    # tài khoản (chỉ có khi máy chủ cấu hình Supabase)
    cloud_on: bool = cloud.ENABLED
    email: str = ""
    uname: str = ""
    avatar: str = ""
    sync_state: str = ""  # "" | busy | ok | err
    sync_at: str = ""
    _uid: str = ""
    _dirty: bool = False
    _last_sync: float = 0.0

    @rx.var
    def t(self) -> dict[str, str]:
        return T.get(self.lang, T["vi"])

    @rx.var
    def signed_in(self) -> bool:
        return bool(self.email or self._uid)

    def _welcome_if_new(self):
        return None  # đã bỏ trang hướng dẫn lần đầu: người dùng vào thẳng trang chủ
        if self.onb == "1":
            return None
        if self.done_raw in ("", "[]") and self.ch_raw in ("", "{}"):
            path = str(self.router.url.path or "/")
            return rx.redirect("/welcome") if path in ("/", "") else None
        self.onb = "1"
        return None

    # ---------- đồng bộ ----------
    @rx.event
    def boot(self):
        """Gọi khi mở mỗi trang: khởi tạo đăng nhập và đồng bộ nếu cần (tối đa mỗi phút một lần)."""
        if not cloud.ENABLED:
            return None
        if self._uid and not self._dirty and time.time() - self._last_sync < 60:
            return None
        return rx.call_script(f"window.tt.auth.init({json.dumps(cloud.URL)}, {json.dumps(cloud.ANON)})", callback=S.sync_cb)

    @rx.event
    def sync_now(self):
        if not cloud.ENABLED:
            return None
        self._dirty = True
        return rx.call_script("window.tt.auth.token()", callback=S.sync_cb)

    @rx.event(background=True)
    async def sync_cb(self, token: str):
        if not isinstance(token, str) or not token:
            async with self:
                self.email, self.uname, self.avatar, self._uid, self.sync_state = "", "", "", "", ""
                self._last_sync = time.time()
                ev = self._welcome_if_new()
            if ev:
                yield ev
            return
        async with self:
            self.sync_state = "busy"
        try:
            u = await cloud.user(token)
            remote = await cloud.pull(token, u["id"])
            async with self:
                self._uid, self.email, self.uname, self.avatar = u["id"], u["email"], u["name"], u["avatar"]
                local = cloud.pack(self.done_raw, self.ch_raw, self.place_raw, self.cur_lv)
                merged = cloud.merge(local, remote)
                if merged != local:
                    self.done_raw = json.dumps(merged["done"])
                    self.ch_raw = json.dumps(merged["ch"], ensure_ascii=False, separators=(",", ":"))
                    self.place_raw = json.dumps(merged["place"]) if merged["place"] else ""
                    self.cur_lv = str(merged["lv"])
            if merged != remote:
                await cloud.push(token, u["id"], merged)
            async with self:
                self.sync_state, self._dirty, self._last_sync = "ok", False, time.time()
                self.sync_at = ""
                ev = self._welcome_if_new()
        except cloud.CloudError as e:
            async with self:
                self.sync_state = "err" if e.code != "auth" else ""
                self._last_sync = time.time()
                ev = self._welcome_if_new()
        if ev:
            yield ev

    @rx.event
    def set_contrib(self, on: bool):
        self.contrib = "1" if on else ""

    def _can_contrib(self) -> bool:
        return cloud.ENABLED and self.contrib == "1" and bool(self._uid)

    @rx.event(background=True)
    async def send_contrib(self, token: str):
        """Gửi mẫu đang chờ (self._pending) lên máy chủ bằng token đăng nhập hiện tại."""
        async with self:
            item, uid = self._pending, self._uid
            self._pending = {}
        if not item or not isinstance(token, str) or not token or not uid:
            return
        try:
            await cloud.contribute(token, uid, item["kind"], item["label"], item["payload"])
        except cloud.CloudError:
            pass

    _pending: dict = {}

    def _queue_contrib(self, kind: str, label: str, payload: dict):
        if not self._can_contrib():
            return None
        self._pending = {"kind": kind, "label": label, "payload": payload}
        return rx.call_script("window.tt.auth.token()", callback=S.send_contrib)

    @rx.event
    def sign_google(self):
        return rx.call_script("window.tt.auth.google()")

    @rx.event
    def sign_out(self):
        self.email, self.uname, self.avatar, self._uid, self.sync_state = "", "", "", "", ""
        return rx.call_script("window.tt.auth.signOut()")

    @rx.event
    def set_lang(self, v: str):
        self.lang = v if v in T else "vi"
        return rx.call_script(f"document.documentElement.lang = {json.dumps({'fil': 'fil', 'th': 'th', 'id': 'id', 'en': 'en'}.get(self.lang, 'vi'))}")

    # --- tiện ích ---
    def _tx(self, key: str, **kw) -> str:
        s = T.get(self.lang, T["vi"]).get(key, key)
        for k, v in kw.items():
            s = s.replace("{" + k + "}", str(v))
        return s

    def _done(self) -> set[str]:
        try:
            return set(json.loads(self.done_raw or "[]"))
        except Exception:  # noqa: BLE001
            return set()

    def _ch(self) -> dict:
        try:
            o = json.loads(self.ch_raw or "{}")
            return o if isinstance(o, dict) else {}
        except Exception:  # noqa: BLE001
            return {}

    def _save_ch(self, o: dict):
        self.ch_raw = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
        self._dirty = True

    def _user(self) -> str:
        if self._uid:
            return "u:" + self._uid
        try:
            return self.router.session.client_token
        except Exception:  # noqa: BLE001
            return "anon"

    def _ai_err(self, e: Exception) -> str:
        code = getattr(e, "code", "failed")
        return self._tx({"no_key": "ai_no_key", "limit": "ai_limit", "busy": "ai_busy"}.get(code, "ai_failed"))

    def _lv(self) -> int:
        st = self._ch()
        if "lv" in st:
            return int(st["lv"])
        try:
            return int(self.cur_lv)
        except ValueError:
            return 0


class Home(S):
    @rx.event
    def first_run(self):
        """Lần đầu mở app (chưa có tiến độ nào) thì vào trang hướng dẫn.
        Khi có tài khoản, việc này để sau khi đồng bộ xong (S.sync_cb), tránh bắt người đã đăng nhập làm lại."""
        return None

    @rx.event
    def pick_level(self, lv: str):
        self.cur_lv = lv

    @rx.var
    def lv(self) -> int:
        try:
            return max(0, min(6, int(self.cur_lv)))
        except ValueError:
            return 0

    @rx.var
    def level_tabs(self) -> list[dict[str, str]]:
        out = []
        for i in range(7):
            L = data.LEVELS[str(i)]
            out.append({"i": str(i), "seal": data.LEVEL_SEAL[i], "zh": L["zh"], "cefr": L["cefr"], "c": data.LEVEL_COLORS[i][0], "lt": data.LEVEL_COLORS[i][1]})
        return out

    @rx.var
    def lv_info(self) -> dict[str, str]:
        i = self.lv
        L = data.LEVELS[str(i)]
        done = self._done()
        ls = data.lessons_of(i)
        n = sum(1 for x in ls if x["id"] in done)
        cnt = data.level_count(i)
        return {
            "seal": data.LEVEL_SEAL[i], "zh": L["zh"], "name": L.get(self.lang) or L["en"], "cefr": L["cefr"],
            "words": f"{cnt:,}".replace(",", "." if self.lang == "vi" else ",") + ("+" if i == 6 else ""),
            "done": f"{n}/{len(ls)}", "c": data.LEVEL_COLORS[i][0], "lt": data.LEVEL_COLORS[i][1],
            "hours": L.get("hoursIn", ""),
        }

    @rx.var
    def lesson_cards(self) -> list[dict[str, str]]:
        done = self._done()
        c, lt = data.LEVEL_COLORS[self.lv]
        return [
            {"id": x["id"], "no": f"{int(x['no']):02d}", "zh": x["title"]["zh"], "tr": x["title"].get(self.lang) or x["title"]["en"],
             "icon": data.ICONS.get(x["id"], "book-open"), "done": "1" if x["id"] in done else "", "c": c, "lt": lt}
            for x in data.lessons_of(self.lv)
        ]

    @rx.var
    def next_lesson(self) -> dict[str, str]:
        done = self._done()
        for x in data.lessons_of(self.lv) + data.LESSONS:
            if x["id"] not in done:
                return {"id": x["id"], "zh": x["title"]["zh"], "tr": x["title"].get(self.lang) or x["title"]["en"], "icon": data.ICONS.get(x["id"], "book-open"),
                        "first": "1" if not done else ""}
        return {"id": "0-01", "zh": "你好", "tr": "", "icon": "hand-waving", "first": ""}

    @rx.var
    def word_day(self) -> dict[str, str]:
        ok = (lambda w: bool(w[5])) if self.lang == "vi" else (lambda w: bool(w[4]))
        P = [i for i in data.pool(self.lv) if len(data.form(data.BY_ID[i])) == 1 and ok(data.BY_ID[i])] or list(data.pool(self.lv))
        r = random.Random(today() + str(self.lv))
        w = data.BY_ID[P[r.randrange(len(P))]]
        row = data.word_row(w, self.lang)
        # Nghĩa tiếng Anh từ điển đôi khi rất dài, chỉ giữ 2 nghĩa đầu cho thẻ "từ của ngày"
        parts = [x.strip() for x in re.split(r"[;；]", row.get("m", "")) if x.strip()]
        if parts:
            row["m"] = "; ".join(parts[:2])[:60]
        return row

    @rx.var
    def date_zh(self) -> str:
        d = dt.date.today()
        return f"{d.month}月{d.day}日 · 星期" + "一二三四五六日"[d.weekday()]


class Lesson(S):
    tab: str = "vocab"
    rec_k: str = ""  # thẻ đang ghi âm: "<id>:w" (từ) hoặc "<id>:s" (câu ví dụ)
    pr: dict[str, dict[str, str]] = {}  # kết quả chấm phát âm theo thẻ
    mic_err: str = ""
    q: list[dict[str, str]] = []
    q_opts: list[list[str]] = []
    qi: int = 0
    picked: int = -1
    score: int = 0
    finished: bool = False

    @rx.var
    def les(self) -> dict[str, str]:
        x = data.LESSON_BY_ID.get(self._lid()) or data.LESSONS[0]
        lv = int(x["level"])
        c, lt = data.LEVEL_COLORS[lv]
        L = data.LEVELS[str(lv)]
        return {"id": x["id"], "zh": x["title"]["zh"], "tr": x["title"].get(self.lang) or x["title"]["en"], "goal": (x.get("goal") or {}).get(self.lang) or (x.get("goal") or {}).get("en", ""),
                "c": c, "lt": lt, "lv": L.get(self.lang) or L["en"], "cefr": L["cefr"], "no": f"{int(x['no']):02d}", "icon": data.ICONS.get(x["id"], "book-open"),
                "seal": data.LEVEL_SEAL[lv], "done": "1" if x["id"] in self._done() else "", "has_text": "1" if x.get("dialogue") or x.get("reading") else ""}

    def _lid(self) -> str:
        path = str(self.router.url.path or "")
        return path.rstrip("/").split("/")[-1] if "/lesson/" in path else "0-01"

    def _x(self) -> dict:
        return data.LESSON_BY_ID.get(self._lid()) or data.LESSONS[0]

    @rx.var
    def vocab(self) -> list[dict[str, str]]:
        x = self._x()
        out = []
        for i in x["words"] + x.get("extra", []):
            if i not in data.BY_ID:
                continue
            r = data.word_row(data.BY_ID[i], self.lang)
            for k in ("w", "s"):
                key = f"{i}:{k}"
                res = self.pr.get(key, {})
                r["k" + k] = key
                r["sc" + k] = res.get("score", "")
                r["h" + k] = res.get("html", "")
                r["n" + k] = res.get("note", "")
                r["g" + k] = res.get("grade", "")
            out.append(r)
        return out

    # ---------- ghi âm và chấm phát âm (từ + câu) ----------
    @rx.event
    def rec(self, key: str):
        if self.rec_k:
            return rx.call_script("window.tt.stopListen()")
        self.rec_k, self.mic_err = key, ""
        return rx.call_script(f"window.tt.listen({json.dumps(key)})", callback=Lesson.rec_cb)

    @rx.event
    def rec_cb(self, res: dict):
        key, self.rec_k = self.rec_k, ""
        res = res if isinstance(res, dict) else {}
        heard = res.get("heard", "")
        if not heard:
            self.mic_err = self._tx("mic_no") if res.get("err") in ("nosr", "not-allowed", "service-not-allowed", "start") else self._tx("pr_none")
            return
        wid, kind = key.split(":")
        w = data.BY_ID.get(int(wid))
        if not w:
            return
        target = data.form(w) if kind == "w" else (w[7] or "")
        sc = data.pron_score(target, heard)
        g = sc["score"]
        grade = self._tx("pr_great") if g >= 85 else self._tx("pr_good") if g >= 60 else self._tx("pr_more")
        notes = data.pron_notes(sc["items"], self.lang)
        note = self._tx("heard") + ": " + heard + (" | " + notes if notes and g < 100 else "")
        self.pr = {**self.pr, key: {"score": str(g), "html": data.pron_html(sc["items"]), "note": note, "grade": grade, "heard": heard}}

    @rx.event
    def play_mine(self, key: str):
        return rx.call_script(f"window.tt.playMine({json.dumps(key)})")

    @rx.var
    def dialog(self) -> list[dict[str, str]]:
        return [{"sp": d.get("sp", ""), "zh": d["zh"], "tr": d.get(self.lang) or d.get("en", "")} for d in self._x().get("dialogue") or []]

    @rx.var
    def reading(self) -> list[dict[str, str]]:
        return [{"zh": d["zh"], "tr": d.get(self.lang) or d.get("en", "")} for d in self._x().get("reading") or []]

    @rx.var
    def grammar(self) -> list[dict[str, str]]:
        out = []
        for g in self._x().get("grammar") or []:
            ex = g.get("ex") or []
            out.append({"p": g["p"], "d": g.get(self.lang) or g.get("en", ""),
                        "ex": " · ".join(e["zh"] for e in ex[:3]), "ext": " · ".join((e.get(self.lang) or e.get("en", "")) for e in ex[:3])})
        return out

    @rx.event
    def set_tab(self, t: str):
        self.tab = t
        if t == "quiz" and not self.q:
            self.new_quiz()

    @rx.event
    def new_quiz(self):
        x = self._x()
        lv = int(x["level"])
        ws = [data.BY_ID[i] for i in x["words"] if i in data.BY_ID and data.has_mean(data.BY_ID[i])]
        random.shuffle(ws)
        qs, opts = [], []
        for w in ws[:6]:
            d = data.distract(w, lv, 3, lambda o: data.mean(o, self.lang), self.lang)
            o = data.shuffled([w, *d])
            qs.append({"q": data.form(w), "k": w[2], "a": str(o.index(w)), "zh": ""})
            opts.append([data.mean(v, self.lang) for v in o])
        for qq in x.get("quiz") or []:
            order = data.shuffled(list(range(len(qq["opts"]))))
            qs.append({"q": qq["q"], "k": "", "a": str(order.index(qq["a"])), "zh": "1"})
            opts.append([qq["opts"][i] for i in order])
        self.q, self.q_opts, self.qi, self.picked, self.score, self.finished = qs, opts, 0, -1, 0, False

    @rx.var
    def cur_q(self) -> dict[str, str]:
        return self.q[self.qi] if 0 <= self.qi < len(self.q) else {"q": "", "k": "", "a": "0", "zh": ""}

    @rx.var
    def cur_opts(self) -> list[str]:
        return self.q_opts[self.qi] if 0 <= self.qi < len(self.q_opts) else []

    @rx.event
    def answer(self, j: int):
        if self.picked >= 0:
            return
        self.picked = j
        if str(j) == self.cur_q["a"]:
            self.score += 1
        return rx.call_script("window.tt.say(" + json.dumps(self.cur_q["q"], ensure_ascii=False) + ")") if not self.cur_q["zh"] else None

    @rx.event
    def next_q(self):
        self.picked = -1
        self.qi += 1
        if self.qi >= len(self.q):
            self.finished = True
            if self.q and self.score / len(self.q) >= 0.6:
                d = self._done()
                d.add(self._x()["id"])
                self.done_raw = json.dumps(sorted(d))
                self._dirty = True

    @rx.event
    def mark_done(self):
        d = self._done()
        d.add(self._x()["id"])
        self.done_raw = json.dumps(sorted(d))
        return S.sync_now

    @rx.event
    def on_load(self):
        self.tab = "vocab"
        self.q, self.q_opts, self.finished = [], [], False


SR_LANG = {"vi": "vi-VN", "en": "en-US", "id": "id-ID", "th": "th-TH", "fil": "fil-PH"}
SENT_END = re.compile(r"[。！？!?.,，；;、]")


def _is_sentence(q: str) -> bool:
    """Câu (không phải một từ): chữ Hán có từ 2 từ trở lên, hoặc chữ thường có từ 3 tiếng trở lên hay có dấu câu."""
    q = q.strip()
    if not q:
        return False
    han = [c for c in q if data.is_han(c)]
    if han:
        return len(han) >= 3 and len([t for t, v in data.segment(q) if data.is_han(t)]) >= 2
    return len(q.split()) >= 3 or bool(SENT_END.search(q.rstrip(".?!")))


class Dict(S):
    query: str = ""
    rows: list[dict[str, str]] = []
    seg: list[dict[str, str]] = []
    trans: str = ""
    loading: bool = False
    err: str = ""
    sent: bool = False  # đang tra một câu / đoạn
    src_zh: bool = True  # câu nhập vào là tiếng Trung
    zh_out: str = ""  # câu tiếng Trung AI dịch ra (khi người học gõ tiếng Việt, tiếng Anh…)
    py_out: str = ""
    mic: str = ""  # "" | zh | me
    img_url: str = ""
    img_busy: bool = False
    _done_q: str = ""
    _img: tuple = ()
    hw_open: bool = False  # bảng viết tay để tra (mô hình CNN tự huấn luyện, xem dli/)
    hw_cands: list[dict[str, str]] = []
    _hw_png: str = ""
    _hw_top: str = ""

    # ---------- tra bằng chữ viết tay ----------
    @rx.event
    def toggle_hw(self):
        self.hw_open = not self.hw_open
        self.hw_cands = []
        if self.hw_open:
            return rx.call_script("setTimeout(() => window.tt.pad('hwpad'), 60)")
        return None

    @rx.event
    def hw_recognize(self):
        return rx.call_script("window.tt.padData('hwpad')", callback=Dict.hw_cb)

    @rx.event
    def hw_cb(self, url: str):
        if not hwr.MODEL or not isinstance(url, str) or not url.startswith("data:image"):
            return
        arr = hwr.MODEL.array_from_data_url(url)
        res = hwr.MODEL.predict_array(arr, 6)
        self.hw_cands = [{"c": c, "p": f"{p * 100:.0f}%"} for c, p in res]
        self._hw_png = hwr.to_png_b64(arr)
        self._hw_top = res[0][0] if res else ""

    @rx.event
    def hw_clear(self):
        self.hw_cands = []
        return rx.call_script("window.tt.padClear('hwpad')")

    @rx.event
    def hw_pick(self, ch: str):
        q = (self.query or "").rstrip("\n") + ch
        self._apply(q)
        self.hw_cands = []
        ev = [rx.set_value("dictq", q), rx.call_script("window.tt.padClear('hwpad')")]
        if self._hw_png:  # mẫu có nhãn do người dùng xác nhận: dữ liệu tốt nhất để huấn luyện lại
            c = self._queue_contrib("hw", ch, {"png": self._hw_png, "top1": self._hw_top, "model": "hanzi_cnn_v1"})
            if c:
                ev.append(c)
        self._hw_png = ""
        return ev

    @rx.event
    def set_query(self, v: str):
        self._apply(v)

    def _apply(self, v: str):
        same = v.strip() == self.query.strip()
        self.query = v
        if same:  # chỉ thêm khoảng trắng hoặc xuống dòng (ví dụ bấm Enter) thì giữ nguyên kết quả
            return
        self.trans, self.err, self.zh_out, self.py_out = "", "", "", ""
        q = v.strip()
        self.sent = _is_sentence(q)
        self.src_zh = data.is_han(q)
        if self.sent and self.src_zh:
            self.seg = data.analyze(q, self.lang)
            self.rows = []
        else:
            self.seg = []
            self.rows = data.search(q, self.lang) if q and not self.sent else []

    @rx.event
    def submit(self, form: dict | None = None):
        if self.sent or self.query.strip():
            return Dict.translate
        return None

    @rx.event
    def key(self, k: str):
        if k == "Enter" and self.sent:
            return Dict.translate
        return None

    @rx.event
    def example(self, v: str):
        return Dict.set_query(v)

    @rx.event(background=True)
    async def translate(self):
        async with self:
            text, lang, user, src_zh = self.query.strip(), self.lang, self._user(), self.src_zh
            if not text or (text == self._done_q and (self.trans or self.zh_out)):
                return
            self.loading, self.err, self.trans, self.zh_out, self.py_out = True, "", "", "", ""
        try:
            if src_zh:
                out = await ai.generate(
                    f"Translate this Traditional Chinese (Taiwan Mandarin) text into natural, accurate {ai.LANG_NAME[lang]} for a language learner. "
                    f"Keep paragraph breaks and the meaning of every sentence. Output only the translation.\n\n{text[:4000]}",
                    user=user, temperature=0.2,
                )
                async with self:
                    self.trans, self._done_q = out, text
            else:
                j = await ai.generate_json(
                    "Translate this text into natural Traditional Chinese as used in Taiwan, for a language learner. "
                    'Return only JSON: {"zh": "translation in Traditional Chinese", "pinyin": "pinyin with tone marks, words separated by spaces"}.\n\n' + text[:2000],
                    user=user, temperature=0.2,
                )
                zh = str(j.get("zh", "")).strip()
                async with self:
                    self.zh_out, self.py_out, self._done_q = zh, str(j.get("pinyin", "")), text
                    self.seg = data.analyze(zh, self.lang) if zh else []
        except ai.AIError as e:
            async with self:
                self.err = self._ai_err(e)
        finally:
            async with self:
                self.loading = False

    # ---------- tra bằng giọng nói ----------
    @rx.event
    def listen(self, which: str):
        if self.mic:
            return rx.call_script("window.tt.stopListen()")
        self.mic, self.err = which, ""
        lang = "zh-TW" if which == "zh" else SR_LANG.get(self.lang, "en-US")
        return rx.call_script(f"window.tt.listen(null, {json.dumps(lang)})", callback=Dict.heard)

    @rx.event
    def heard(self, res: dict):
        self.mic = ""
        res = res if isinstance(res, dict) else {}
        text = (res.get("heard") or "").strip()
        if not text:
            self.err = self._tx("mic_no") if res.get("err") in ("nosr", "not-allowed", "service-not-allowed", "start") else self._tx("pr_none")
            return None
        self._apply(text)
        ev = [rx.set_value("dictq", text)]
        if self.sent:
            ev.append(Dict.translate)
        return ev

    # ---------- tra bằng hình ảnh ----------
    @rx.event
    async def upload(self, files: list[rx.UploadFile]):
        if not files:
            return None
        f = files[0]
        raw = await f.read()
        mt = f.content_type or "image/jpeg"
        if not mt.startswith("image/"):
            mt = "image/jpeg"
        raw = raw[:6_000_000]
        self.img_url = f"data:{mt};base64," + base64.b64encode(raw).decode()
        self._img = (raw, mt)
        self.err = ""
        return Dict.read_photo

    @rx.event
    def clear_photo(self):
        self.img_url, self._img = "", ()

    @rx.event(background=True)
    async def read_photo(self):
        async with self:
            img, lang, user = self._img, self.lang, self._user()
            self.img_busy, self.loading = True, True
        try:
            j = await ai.generate_json(
                "Read all the Chinese text in this photo (a menu, sign, notice, label or book page). "
                f'Return only JSON: {{"text": "the Chinese text exactly as written, in Traditional Chinese, keeping line breaks", "translation": "a natural {ai.LANG_NAME[lang]} translation"}}. '
                'If there is no Chinese text, return {"text": "", "translation": ""}.',
                user=user, images=[img], smart=True,
            )
            text = str(j.get("text", "")).strip()
            async with self:
                if not text:
                    self.err = self._tx("photo_none")
                else:
                    self._apply(text)
                    self.seg = data.analyze(text, self.lang)
                    self.sent, self.src_zh, self.rows = True, True, []
                    self.trans, self._done_q = str(j.get("translation", "")), text
            if text:
                yield rx.set_value("dictq", text)
        except ai.AIError as e:
            async with self:
                self.err = self._ai_err(e)
        finally:
            async with self:
                self.img_busy, self.loading = False, False
