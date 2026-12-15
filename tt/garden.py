"""Trồng cây: học theo lịch lặp lại ngắt quãng, cây mai lớn theo số từ đã thuộc, lộ trình riêng."""

from __future__ import annotations

import datetime as dt
import json
import random

import reflex as rx

from . import ai, data
from .state import S, day_no, today
from .ui import busy, err_text, ph, plant, say_js, seal, shell, spk

IV = [0, 1, 3, 7, 16, 35]
PACES = ["10", "20", "30", "50"]
QKEY = {"mean": "q_mean", "listen": "q_listen", "rev": "q_rev", "tone": "q_tone", "cloze": "q_cloze"}


def stage_of(p: float, passed: bool, ing: int) -> int:
    if passed:
        return 6
    return 5 if p >= 0.75 else 4 if p >= 0.55 else 3 if p >= 0.35 else 2 if p >= 0.15 else 1 if (p > 0 or ing > 0) else 0


class Garden(S):
    setup_open: bool = False
    setup_lv: str = "0"
    setup_pace: str = "20"
    coach_text: str = ""
    # phiên học
    _q: list[dict] = []
    _first: dict[str, bool] = {}
    _fresh: list[int] = []
    _due: list[int] = []
    _retries: dict[str, int] = {}
    mode: str = ""  # sess | test | sum
    pos: int = 0
    total_q: int = 0
    item: dict[str, str] = {}
    item_opts: list[str] = []
    word: dict[str, str] = {}
    picked: int = -1
    ans_i: int = -1
    ok: int = 0
    tot: int = 0
    summary: dict[str, str] = {}
    # lộ trình
    pl_on: bool = False
    pl_i: int = 0
    pl_lv: int = 2
    pl_word: str = ""
    pl_opts: list[str] = []
    pl_ans: str = ""
    _pl_hist: list[list] = []
    _pl_used: list[int] = []
    plan_sum: str = ""
    plan_days: list[dict[str, str]] = []
    plan_busy: bool = False
    plan_err: str = ""

    # ----- số liệu -----
    def _stats(self, st: dict) -> dict:
        lv = int(st.get("lv", 0))
        P, M, td = data.pool(lv), st.get("W", {}), day_no(today())
        learned = learning = due = 0
        for i in P:
            r = M.get(str(i))
            if not r:
                continue
            if r[0] >= 3:
                learned += 1
            else:
                learning += 1
            if r[1] <= td:
                due += 1
        unseen = sum(1 for i in P if str(i) not in M)
        return {"total": len(P), "learned": learned, "learning": learning, "due": due, "unseen": unseen, "p": learned / len(P) if P else 0}

    @rx.var
    def has_setup(self) -> bool:
        return "lv" in self._ch()

    @rx.var
    def g(self) -> dict[str, str]:
        st = self._ch()
        if "lv" not in st:
            return {}
        lv = int(st["lv"])
        sx = self._stats(st)
        passed = bool((st.get("passed") or {}).get(str(lv)))
        stg = stage_of(sx["p"], passed, sx["learning"])
        missed = max(0, day_no(today()) - day_no(st["last"]) - 1) if st.get("last") else 0
        pace = int(st.get("pace", 20))
        n_new = min(pace, sx["unseen"])
        mins = max(1, round((n_new * 3 + min(sx["due"], 80)) * 0.25))
        pct = round(sx["p"] * 100)
        L = data.LEVELS[str(lv)]
        nf = (lambda n: f"{n:,}".replace(",", "." if self.lang == "vi" else ","))
        # dự kiến ngày hoàn thành
        left = max(0, int(sx["total"] * 0.9) - sx["learned"])
        eta = (dt.date.today() + dt.timedelta(days=int(left / max(1, pace) * 1.6))).isoformat() if left else "—"
        return {
            "lv": str(lv), "seal": data.LEVEL_SEAL[lv], "cefr": L["cefr"], "zh": L["zh"], "name": L.get(self.lang) or L["en"],
            "c": data.LEVEL_COLORS[lv][0], "stage": str(stg), "stage_name": self._tx(f"st{stg}"),
            "learned": nf(sx["learned"]), "total": nf(sx["total"]), "learning": nf(sx["learning"]), "due": str(sx["due"]), "new": str(n_new),
            "pct": str(pct), "streak": str(st.get("streak", 0) if missed == 0 else 0), "best": str(st.get("best", 0)), "pace": str(pace),
            "min": self._tx("min", n=mins), "wilt": "1" if missed >= 2 else "", "wilt_txt": self._tx("wilt", n=missed),
            "can_test": "1" if pct >= 90 and not passed else "", "passed": "1" if passed else "", "lock": self._tx("test_lock", p=pct),
            "nothing": "1" if sx["due"] == 0 and n_new == 0 else "", "eta": eta,
        }

    @rx.var
    def stage(self) -> int:
        try:
            return int(self.g.get("stage", "0"))
        except ValueError:
            return 0

    @rx.var
    def wilt(self) -> bool:
        return self.g.get("wilt") == "1"

    @rx.var
    def heat(self) -> list[str]:
        st = self._ch()
        days = st.get("days", {})
        td = dt.date.today()
        start = td - dt.timedelta(days=td.weekday() + 28)
        out = []
        for k in range(35):
            d = start + dt.timedelta(days=k)
            if d > td:
                out.append("x")
                continue
            n = (days.get(d.isoformat()) or {}).get("tot", 0)
            c = "l3" if n >= 40 else "l2" if n >= 15 else "l1" if n > 0 else ""
            out.append(c + (" td" if d == td else ""))
        return out

    @rx.var
    def level_opts(self) -> list[dict[str, str]]:
        return [{"i": str(i), "seal": data.LEVEL_SEAL[i], "cefr": data.LEVELS[str(i)]["cefr"], "zh": data.LEVELS[str(i)]["zh"], "c": data.LEVEL_COLORS[i][0], "n": str(data.level_count(i))} for i in range(7)]

    # ----- cài đặt -----
    @rx.event
    def open_setup(self):
        st = self._ch()
        self.setup_lv = str(st.get("lv", self.cur_lv or "0"))
        self.setup_pace = str(st.get("pace", 20))
        self.setup_open = True

    @rx.event
    def set_setup_lv(self, v: str):
        self.setup_lv = v

    @rx.event
    def set_setup_pace(self, v: str):
        self.setup_pace = v

    @rx.event
    def save_setup(self):
        st = self._ch()
        st["lv"], st["pace"] = int(self.setup_lv), int(self.setup_pace)
        st.setdefault("W", {})
        st.pop("coach", None)
        self._save_ch(st)
        self.setup_open = False
        self.coach_text = ""
        return Garden.load_coach

    # ----- AI huấn luyện viên -----
    @rx.event(background=True)
    async def load_coach(self):
        async with self:
            st = self._ch()
            if "lv" not in st:
                return
            ts = today()
            c = st.get("coach") or {}
            if c.get("date") == ts and c.get("lang") == self.lang:
                self.coach_text = c.get("text", "")
                return
            sx = self._stats(st)
            lang, user = self.lang, self._user()
            weak = [data.form(data.BY_ID[int(i)]) for i, r in sorted((st.get("W") or {}).items(), key=lambda kv: -kv[1][2]) if r[2] >= 2 and int(i) in data.BY_ID][:5]
            fallback = self._tx("nothing") if sx["due"] == 0 and sx["unseen"] == 0 else (
                f"Hôm nay bạn có {sx['due']} từ cần ôn và {min(int(st.get('pace', 20)), sx['unseen'])} từ mới. Ôn trước, học mới sau để nhớ lâu hơn."
                if lang == "vi" else f"Today you have {sx['due']} reviews and {min(int(st.get('pace', 20)), sx['unseen'])} new words. Review first, then learn new words.")
            self.coach_text = fallback
            if not ai.available():
                return
            prompt = (
                f"You are an encouraging Mandarin study coach. Write 2 short sentences in {ai.LANG_NAME[lang]} for a learner at TOCFL {ai.LEVEL_CEFR[int(st['lv'])]}. "
                f"Facts: {sx['learned']} of {sx['total']} level words mastered, {sx['learning']} in progress, {sx['due']} reviews due today, pace {st.get('pace', 20)} new words a day, "
                f"streak {st.get('streak', 0)} days. Words they often get wrong: {'、'.join(weak) or 'none'}. Give one concrete tip for today. No greeting, no emoji, plain text."
            )
        try:
            txt = (await ai.generate(prompt, user=user, temperature=0.7)).strip()
        except ai.AIError:
            return
        async with self:
            self.coach_text = txt
            st = self._ch()
            st["coach"] = {"date": ts, "lang": lang, "text": txt}
            self._save_ch(st)

    # ----- phiên học -----
    def _render(self):
        self.picked, self.ans_i = -1, -1
        if self.pos >= len(self._q):
            if self.mode == "test":
                self._finish_test()
            else:
                self._finish()
            return None
        it = self._q[self.pos]
        w = data.BY_ID[it["id"]]
        self.word = data.word_row(w, self.lang)
        if it["type"] == "intro":
            self.item = {"type": "intro", "k": self._tx("new_card"), "prompt": "", "ans": ""}
            self.item_opts = []
            return say_js(data.form(w))
        self.item = {"type": it["type"], "k": self._tx(QKEY[it["type"]]), "prompt": it["prompt"], "ans": it["ans"]}
        self.item_opts = list(it["opts"])
        self.ans_i = it["opts"].index(it["ans"])
        if it["type"] == "listen":
            return say_js(it["prompt"])
        return None

    @rx.event
    def start(self):
        st = self._ch()
        if "lv" not in st:
            return Garden.open_setup
        lv, M, td = int(st["lv"]), st.get("W", {}), day_no(today())
        P = data.pool(lv)
        due = sorted([i for i in P if str(i) in M and M[str(i)][1] <= td], key=lambda i: M[str(i)][1])[:80]
        fresh = [i for i in P if str(i) not in M][: int(st.get("pace", 20))]
        q: list[dict] = []
        for k in range(0, len(fresh), 5):
            ch = fresh[k : k + 5]
            q += [{"id": i, "type": "intro"} for i in ch]
            q += [data.make_q(i, "mean", lv, self.lang) for i in data.shuffled(ch)]
        rev = lambda b: ["cloze", "rev", "tone"] if b >= 3 else ["listen", "mean", "rev"]  # noqa: E731
        q += [data.make_q(i, random.choice(rev(M[str(i)][0])), lv, self.lang) for i in data.shuffled(due)]
        q += [data.make_q(i, random.choice(["listen", "rev", "tone"]), lv, self.lang) for i in data.shuffled(fresh)]
        self._q, self._first, self._fresh, self._due, self._retries = q, {}, fresh, due, {}
        self.mode, self.pos, self.ok, self.tot, self.total_q = "sess", 0, 0, 0, len(q)
        return [e for e in (rx.redirect("/garden/session"), self._render()) if e is not None]

    @rx.event
    def start_test(self):
        st = self._ch()
        lv = int(st.get("lv", 0))
        P = list(data.pool(lv))
        M = st.get("W", {})
        ids = [i for i in P if str(i) in M and M[str(i)][0] >= 1]
        random.shuffle(ids)
        ids = ids[:30]
        rest = [i for i in P if i not in ids]
        random.shuffle(rest)
        ids += rest[: 30 - len(ids)]
        self._q = [data.make_q(i, random.choice(["mean", "listen", "rev", "tone", "cloze"]), lv, self.lang) for i in ids]
        self.mode, self.pos, self.ok, self.tot, self.total_q = "test", 0, 0, 0, len(self._q)
        return [e for e in (rx.redirect("/garden/session"), self._render()) if e is not None]

    @rx.event
    def got_it(self):
        self.pos += 1
        return self._render()

    @rx.event
    def answer(self, j: int):
        if self.picked >= 0 or self.pos >= len(self._q):
            return
        it = self._q[self.pos]
        good = it["opts"][j] == it["ans"]
        self.picked = j
        if self.mode == "test":
            self.ok += 1 if good else 0
            self.tot += 1
            return None
        k = str(it["id"])
        if k not in self._first:
            self._first[k] = good
        elif not good:
            self._first[k] = False
        self.tot += 1
        self.ok += 1 if good else 0
        if not good:
            self._retries[k] = self._retries.get(k, 0) + 1
            if self._retries[k] <= 3:
                ins = min(len(self._q), self.pos + 4)
                self._q.insert(ins, data.make_q(it["id"], random.choice(["mean", "listen", "rev"]), int(self._ch().get("lv", 0)), self.lang))
                self.total_q = len(self._q)
        return say_js(data.form(data.BY_ID[it["id"]]))

    @rx.event
    def next_item(self):
        self.pos += 1
        return self._render()

    @rx.event
    def quit(self):
        self.mode = ""
        return rx.redirect("/garden")

    def _finish(self):
        st = self._ch()
        W = st.setdefault("W", {})
        td, ts = day_no(today()), today()
        new_master = 0
        for k, good in self._first.items():
            r = W.get(k)
            is_new = int(k) in self._fresh
            if is_new and not r:
                W[k] = [1 if good else 0, td + (1 if good else 0), 0 if good else 1]
            elif r:
                before = r[0]
                if good:
                    r[0] = min(5, r[0] + 1)
                    r[1] = td + IV[r[0]]
                else:
                    r[0] = max(0, min(1, r[0]))
                    r[1] = td + 1
                    r[2] = (r[2] or 0) + 1
                if before < 3 <= r[0]:
                    new_master += 1
        for i in self._fresh:
            r = W.get(str(i))
            if r and r[0] == 0:
                W[str(i)] = [1, td + 1, r[2] or 1]
        days = st.setdefault("days", {})
        d = days.get(ts) or {"tot": 0, "ok": 0, "nw": 0}
        d["tot"] += self.tot
        d["ok"] += self.ok
        d["nw"] += len(self._fresh)
        days[ts] = d
        if st.get("last") != ts:
            gap = day_no(ts) - day_no(st["last"]) if st.get("last") else 99
            st["streak"] = st.get("streak", 0) + 1 if gap == 1 else 1
            st["last"] = ts
        st["best"] = max(st.get("best", 0), st.get("streak", 0))
        st.pop("coach", None)
        self._save_ch(st)
        acc = round(self.ok / self.tot * 100) if self.tot else 0
        self.summary = {"acc": f"{acc}%", "new": str(len(self._fresh)), "rev": str(len(self._due)), "streak": str(st["streak"]), "master": str(new_master), "title": self._tx("sum_t"), "test": ""}
        self.mode = "sum"
        self.coach_text = ""

    def _finish_test(self):
        sc = round(self.ok / len(self._q) * 100) if self._q else 0
        st = self._ch()
        if sc >= 80:
            st.setdefault("passed", {})[str(st.get("lv", 0))] = True
            self._save_ch(st)
        self.summary = {"acc": f"{sc}%", "title": self._tx("test_t"), "test": self._tx("test_pass" if sc >= 80 else "test_fail", s=sc), "new": "", "rev": "", "streak": "", "master": ""}
        self.mode = "sum"

    @rx.event
    def session_load(self):
        if not self.mode:
            return rx.redirect("/garden")

    # ----- lộ trình riêng -----
    @rx.var
    def path(self) -> dict[str, str]:
        st = self._ch()
        lv = int(st.get("lv", self._lv()))
        sx = self._stats({**st, "lv": lv})
        td = day_no(today())
        recent = [d for k, d in (st.get("days") or {}).items() if day_no(k) > td - 14]
        rate = sum(d.get("nw", 0) for d in recent) / 14 if recent else 0
        if len(recent) < 2 or not rate:
            fc = self._tx("fc_no")
        else:
            need = int(sx["total"] * 0.9) - sx["learned"]
            if need <= 0:
                fc = self._tx("fc_done")
            else:
                d = int(need / rate) + 1
                fc = self._tx("fc_txt", r=f"{rate:.1f}", lv=data.LEVELS[str(lv)]["cefr"], d=d, date=(dt.date.today() + dt.timedelta(days=d)).strftime("%d/%m/%Y"))
        try:
            pl = json.loads(self.place_raw) if self.place_raw else None
        except Exception:  # noqa: BLE001
            pl = None
        return {"fc": fc, "learned": str(sx["learned"]), "total": str(sx["total"]), "pct": str(round(sx["p"] * 100)), "cefr": data.LEVELS[str(lv)]["cefr"],
                "place": data.LEVELS[str(pl["lv"])]["cefr"] if pl else "", "place_date": pl.get("date", "") if pl else ""}

    def _word_list(self, cond) -> list[dict[str, str]]:
        st = self._ch()
        td = day_no(today())
        items = [(k, r) for k, r in (st.get("W") or {}).items() if cond(r, td) and int(k) in data.BY_ID]
        return items

    @rx.var
    def weak(self) -> list[dict[str, str]]:
        it = sorted(self._word_list(lambda r, td: r[2] >= 2), key=lambda kv: -kv[1][2])[:12]
        return [data.word_row(data.BY_ID[int(k)], self.lang) for k, _ in it]

    @rx.var
    def risk(self) -> list[dict[str, str]]:
        it = sorted(self._word_list(lambda r, td: 1 <= r[0] <= 3 and r[1] <= td), key=lambda kv: kv[1][1])[:12]
        return [data.word_row(data.BY_ID[int(k)], self.lang) for k, _ in it]

    def _pl_ask(self):
        if self.pl_i >= 16:
            by: dict[int, list[int]] = {}
            for lv, good in self._pl_hist:
                by.setdefault(lv, [0, 0])
                by[lv][1] += 1
                by[lv][0] += 1 if good else 0
            best = 0
            for lv in range(7):
                b = by.get(lv)
                if b and b[0] / b[1] >= 0.6:
                    best = lv
            tail = [h[0] for h in self._pl_hist[-8:]]
            est = round((best + sum(tail) / len(tail)) / 2)
            self.place_raw = json.dumps({"lv": est, "date": today()})
            self.pl_on = False
            return
        P = [i for i in data.pool(self.pl_lv) if i not in self._pl_used]
        wid = random.choice(P)
        self._pl_used.append(wid)
        w = data.BY_ID[wid]
        d = [data.mean(o, self.lang) for o in data.distract(w, self.pl_lv, 3, lambda o: data.mean(o, self.lang), self.lang)]
        self.pl_word, self.pl_ans = data.form(w), data.mean(w, self.lang)
        self.pl_opts = data.shuffled([self.pl_ans, *d])
        self.picked = -1

    @rx.event
    def placement(self):
        self.pl_on, self.pl_i, self.pl_lv, self._pl_hist, self._pl_used = True, 0, 2, [], []
        self._pl_ask()

    @rx.event
    def pl_answer(self, j: int):
        good = self.pl_opts[j] == self.pl_ans
        self._pl_hist.append([self.pl_lv, good])
        self.pl_i += 1
        self.pl_lv = max(0, min(6, self.pl_lv + (1 if good else -1)))
        self._pl_ask()

    @rx.event(background=True)
    async def make_plan(self):
        async with self:
            st = self._ch()
            lv = int(st.get("lv", self._lv()))
            sx = self._stats({**st, "lv": lv})
            p = self.path
            weak = "、".join(w["f"] for w in self.weak) or "none"
            risk = "、".join(w["f"] for w in self.risk) or "none"
            lang, user = self.lang, self._user()
            self.plan_busy, self.plan_err, self.plan_days, self.plan_sum = True, "", [], ""
        prompt = (
            f"You are a Mandarin study planner for a learner preparing for TOCFL. Write in {ai.LANG_NAME[lang]}. Facts: target level {ai.LEVEL_CEFR[lv]}; "
            f"{sx['learned']} of {sx['total']} words mastered; {sx['due']} reviews due; pace {st.get('pace', 20)} new words a day; placement result {p['place'] or 'not taken'}; "
            f"weak words: {weak}; words about to be forgotten: {risk}. Make a realistic 7-day plan, 15-30 minutes a day, mixing review of the weak words, new words, listening, speaking and reading. "
            'Return only JSON: {"summary":"one sentence","days":[{"day":"Day 1","focus":"short","tasks":["task","task"]}]} with exactly 7 days and 2-4 tasks each.'
        )
        try:
            j = await ai.generate_json(prompt, user=user)
            async with self:
                self.plan_sum = str(j.get("summary", ""))
                self.plan_days = [{"day": str(d.get("day", "")), "focus": str(d.get("focus", "")), "tasks": "\n".join(f"• {x}" for x in d.get("tasks", []))} for d in j.get("days", [])]
        except ai.AIError as e:
            async with self:
                self.plan_err = self._ai_err(e)
        finally:
            async with self:
                self.plan_busy = False


# ======================= giao diện =======================


def kpi(v, label, icon: str = "", color: str = "") -> rx.Component:
    return rx.el.div(rx.el.b(ph(icon, 22) if icon else "", v, style={"color": color} if color else {}), rx.el.span(label), class_name="kpi")


def setup_panel() -> rx.Component:
    def lv_btn(o):
        return rx.el.button(
            rx.el.span(o["seal"], class_name="seal-o", style={"color": o["c"], "border_color": o["c"]}),
            rx.el.div(rx.el.b(o["cefr"]), rx.el.span(o["zh"] + " · " + o["n"], class_name="zh")),
            class_name=rx.cond(Garden.setup_lv == o["i"], "lvbtn on", "lvbtn"), style={"--lc": o["c"]}, on_click=Garden.set_setup_lv(o["i"]), type="button",
        )

    return rx.el.div(
        rx.el.h2(S.t["setup_t"], class_name="h2"),
        rx.el.p(S.t["setup_d"], class_name="lead mt-1"),
        rx.el.div(rx.foreach(Garden.level_opts, lv_btn), class_name="levels mt-2"),
        rx.el.div(*[rx.el.button(p, class_name=rx.cond(Garden.setup_pace == p, "chip on", "chip"), on_click=Garden.set_setup_pace(p)) for p in PACES], rx.el.span(S.t["pace"], class_name="muted"), class_name="row"),
        rx.el.div(rx.el.button(ph("plant"), S.t["save"], class_name="btn", on_click=Garden.save_setup), class_name="row mt-2"),
        class_name="card",
    )


def garden_page() -> rx.Component:
    g = Garden.g
    main = rx.fragment(
        rx.el.section(
            rx.el.div(
                rx.el.div(rx.el.span(g["seal"], class_name="seal", style={"width": "34px", "height": "34px", "font_size": "19px", "background": g["c"]}), rx.el.span(g["zh"] + " · " + g["cefr"], class_name="muted"), class_name="row"),
                rx.el.div(g["stage_name"], class_name="stage"),
                rx.el.div(rx.el.b(g["learned"], style={"font_size": "22px"}), " / " + g["total"] + " ", S.t["learned"], " · ", g["learning"], " ", S.t["learning"]),
                rx.el.div(rx.el.i(style={"width": g["pct"] + "%"}), class_name="bar", style={"max_width": "420px"}),
                rx.cond(g["wilt"] == "1", rx.el.p(ph("drop-half-bottom"), " ", g["wilt_txt"], class_name="err")),
                rx.el.p(S.t["garden_lead"], class_name="muted", style={"max_width": "52ch", "margin": "4px 0 0"}),
                class_name="gl",
            ),
            rx.el.div(plant(Garden.stage, Garden.wilt), class_name="gr"),
            class_name="gscene",
        ),
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    rx.el.h3(S.t["today"], class_name="h2"),
                    rx.el.div(kpi(g["due"], S.t["due"]), kpi(g["new"], S.t["new_w"]), class_name="kpis mt-2", style={"grid_template_columns": "1fr 1fr"}),
                    rx.cond(
                        g["nothing"] == "1",
                        rx.el.p(S.t["nothing"], class_name="lead mt-2"),
                        rx.el.div(rx.el.button(ph("plant"), S.t["start_sess"], class_name="btn", on_click=Garden.start), rx.el.span(g["min"], class_name="muted"), class_name="row mt-2"),
                    ),
                    class_name="card",
                    style={"border": "1.5px solid var(--jade)"},
                ),
                rx.el.div(
                    rx.el.div(rx.el.img(src="/bear.svg", alt="", style={"width": "56px", "flex": "none"}), rx.el.div(rx.el.h3(S.t["coach"], class_name="h3"), rx.cond(Garden.coach_text != "", rx.el.p(Garden.coach_text, style={"margin": "6px 0 0", "line_height": "1.6"}), busy(True))), class_name="coach"),
                    class_name="card mt-2",
                ),
                rx.el.div(
                    rx.el.h3(ph("path", 20), " ", S.t["path"], class_name="h3"),
                    rx.el.p(S.t["path_d"], class_name="muted"),
                    rx.el.a(S.t["open_path"], ph("arrow-right"), href="/garden/path", class_name="btn-2"),
                    class_name="card mt-2",
                ),
                rx.el.div(
                    rx.el.h3(ph("trophy", 20), " ", S.t["test_t"], class_name="h3"),
                    rx.cond(g["passed"] == "1", rx.el.p(S.t["st6"], class_name="ok-t"),
                            rx.cond(g["can_test"] == "1", rx.el.button(S.t["test_go"], class_name="btn mt-1", on_click=Garden.start_test), rx.el.p(g["lock"], class_name="muted"))),
                    class_name="card mt-2",
                ),
            ),
            rx.el.div(
                rx.el.div(kpi(g["streak"], S.t["streak"], "fire", "var(--zhu)"), kpi(g["best"], S.t["best"], "medal"), class_name="kpis", style={"grid_template_columns": "1fr 1fr"}),
                rx.el.div(rx.el.h3(S.t["weeks"], class_name="h3 mb-2"), rx.el.div(rx.foreach(Garden.heat, lambda c: rx.el.i(class_name=c, style={"visibility": rx.cond(c == "x", "hidden", "visible")})), class_name="heat"), class_name="card mt-2"),
                rx.el.div(
                    rx.el.h3(S.t["settings"], class_name="h3"),
                    rx.el.p(g["name"] + " · " + g["pace"] + " " + S.t["pace"], class_name="muted"),
                    rx.el.button(S.t["change"], class_name="btn-2", on_click=Garden.open_setup),
                    class_name="card mt-2",
                ),
            ),
            class_name="grid-2 mt-2",
        ),
    )
    return shell(
        rx.cond(Garden.setup_open | ~Garden.has_setup, setup_panel(), main),
    )


def opt(o: rx.Var, j: rx.Var, zh: rx.Var) -> rx.Component:
    cls = rx.cond(Garden.picked >= 0, rx.cond(j == Garden.ans_i, "opt good", rx.cond(j == Garden.picked, "opt bad", "opt")), "opt")
    cls2 = rx.cond(zh, cls + " zh", cls)
    return rx.el.button(o, class_name=rx.cond((Garden.mode == "test") & (Garden.picked >= 0) & (j == Garden.picked), "opt", cls2), on_click=Garden.answer(j), disabled=Garden.picked >= 0, type="button")


def session_page() -> rx.Component:
    it, w = Garden.item, Garden.word
    zh_opts = (it["type"] != "mean") & (it["type"] != "tone")
    prompt = rx.match(
        it["type"],
        ("listen", rx.el.div(rx.el.button(ph("speaker-high"), class_name="spk big", on_click=say_js(it["prompt"])))),
        ("rev", rx.el.div(it["prompt"], class_name="txt")),
        ("cloze", rx.el.div(it["prompt"], class_name="mid")),
        rx.el.div(it["prompt"], class_name="big"),
    )
    q = rx.el.div(
        rx.el.div(rx.el.div(it["k"], class_name="k"), prompt, class_name="qbox"),
        rx.el.div(rx.foreach(Garden.item_opts, lambda o, j: opt(o, j, zh_opts)), class_name="opts"),
        rx.cond(
            Garden.picked >= 0,
            rx.cond(
                Garden.mode == "test",
                rx.el.div(rx.el.button(S.t["next"], ph("arrow-right"), class_name="btn", on_click=Garden.next_item), class_name="row mt-2", style={"justify_content": "flex-end"}),
                rx.el.div(
                    rx.el.div(rx.cond(Garden.picked == Garden.ans_i, rx.el.b("✓ ", S.t["right"]), rx.el.span(rx.el.b(S.t["wrong"] + ": "), rx.el.span(w["w"], class_name="zh", style={"font_size": "20px"}), " " + w["py"] + " — " + w["m"]))),
                    rx.el.button(S.t["cont"], class_name="btn", on_click=Garden.next_item),
                    class_name=rx.cond(Garden.picked == Garden.ans_i, "fb good", "fb bad"),
                ),
            ),
        ),
    )
    intro = rx.el.div(
        rx.el.div(
            rx.el.div(it["k"], class_name="k"),
            rx.el.div(w["w"], class_name="big zh", style={"font_size": "84px"}),
            rx.el.div(w["py"], class_name="py", style={"color": "var(--zhu)", "font_size": "22px", "margin_top": "8px"}),
            rx.el.div(w["m"], style={"font_size": "19px", "margin_top": "4px"}),
            rx.el.div(rx.cond(w["hv"] != "", S.t["hanviet"] + " " + w["hv"] + " · ", ""), w["pos"], class_name="muted mt-1"),
            rx.cond(w["ex"] != "", rx.el.div(rx.el.span(w["ex"], class_name="zh", style={"font_size": "19px"}), rx.el.br(), rx.el.span(w["ext"], class_name="muted"), class_name="mt-2")),
            class_name="qbox wordcard",
        ),
        rx.el.div(spk(w["f"], big=True), rx.el.button(S.t["got_it"], class_name="btn", on_click=Garden.got_it), class_name="row", style={"justify_content": "center"}),
    )
    s = Garden.summary
    summary = rx.el.div(
        rx.el.div(rx.el.div(rx.el.div(plant(Garden.stage, False), style={"width": "200px"}), rx.el.img(src="/bear.svg", alt="", class_name="bear-cheer"), class_name="row", style={"justify_content": "center", "align_items": "flex-end", "flex_wrap": "nowrap"}), rx.el.h2(s["title"], class_name="h2"),
                  rx.cond(s["test"] != "", rx.el.p(s["test"], class_name="lead", style={"margin": "10px auto"}),
                          rx.el.div(kpi(s["acc"], S.t["sum_acc"]), kpi(s["new"], S.t["sum_new"]), kpi(s["rev"], S.t["sum_rev"]), kpi(s["streak"], S.t["streak"], "fire", "var(--zhu)"), class_name="kpis mt-2")),
                  rx.el.a(S.t["back_garden"], href="/garden", class_name="btn mt-2"),
                  class_name="qbox"),
    )
    return shell(
        rx.el.div(
            rx.cond(
                Garden.mode == "sum",
                summary,
                rx.fragment(
                    rx.el.div(
                        rx.el.button(ph("x"), S.t["quit"], class_name="btn-ghost", on_click=Garden.quit),
                        rx.el.div(rx.el.i(style={"width": ((Garden.pos * 100) / rx.cond(Garden.total_q > 0, Garden.total_q, 1)).to_string() + "%"}), class_name="bar", style={"flex": "1"}),
                        rx.el.span((Garden.pos + 1).to_string() + "/" + Garden.total_q.to_string(), class_name="muted"),
                        class_name="qtop",
                    ),
                    rx.cond(it["type"] == "intro", intro, q),
                ),
            ),
            class_name="qwrap",
        )
    )


def wchip(w: dict) -> rx.Component:
    return rx.el.button(rx.el.span(w["f"], class_name="zh", style={"font_size": "18px"}), rx.el.small(w["m"], class_name="muted"), class_name="chip", on_click=say_js(w["f"]), title=w["py"])


def path_page() -> rx.Component:
    p = Garden.path
    placement = rx.cond(
        Garden.pl_on,
        rx.el.div(
            rx.el.div(rx.el.div(rx.el.i(style={"width": (Garden.pl_i * 100 / 16).to_string() + "%"}), class_name="bar", style={"flex": "1"}), rx.el.span((Garden.pl_i + 1).to_string() + "/16", class_name="muted"), class_name="qtop"),
            rx.el.div(rx.el.div(S.t["pick_mean"], class_name="k"), rx.el.div(Garden.pl_word, class_name="big"), class_name="qbox"),
            rx.el.div(rx.foreach(Garden.pl_opts, lambda o, j: rx.el.button(o, class_name="opt", on_click=Garden.pl_answer(j))), class_name="opts"),
        ),
        rx.el.div(
            rx.cond(p["place"] != "", rx.el.p(S.t["place_res"] + ": ", rx.el.b(p["place"], style={"font_size": "22px"}), "  ", rx.el.span(p["place_date"], class_name="muted"))),
            rx.el.button(ph("target"), S.t["place"], class_name="btn", on_click=Garden.placement),
        ),
    )
    return shell(
        rx.el.a(ph("arrow-left"), S.t["garden_t"], href="/garden", class_name="btn-ghost", style={"display": "inline-flex", "gap": "6px", "align_items": "center", "text_decoration": "none"}),
        rx.el.div(rx.el.span("徑", class_name="seal", style={"width": "54px", "height": "54px", "font_size": "30px", "background": "var(--jade)"}),
                  rx.el.div(rx.el.h1(S.t["path"], class_name="h2"), rx.el.p(S.t["path_d"], class_name="muted", style={"margin": "4px 0 0"})), class_name="row mt-1 mb-2"),
        rx.el.div(
            rx.el.div(rx.el.h3(ph("target", 20), " ", S.t["place"], class_name="h3"), rx.el.p(S.t["place_d"], class_name="muted"), placement, class_name="card"),
            rx.el.div(rx.el.h3(ph("chart-line-up", 20), " ", S.t["fc"], class_name="h3"),
                      rx.el.p(rx.el.b(p["learned"], style={"font_size": "26px"}), " / " + p["total"] + " · " + p["cefr"]),
                      rx.el.div(rx.el.i(style={"width": p["pct"] + "%"}), class_name="bar"), rx.el.p(p["fc"], class_name="mt-1"), class_name="card"),
            class_name="grid-2",
        ),
        rx.el.div(
            rx.el.div(rx.el.h3(ph("warning-circle", 20), " ", S.t["weak"], class_name="h3 mb-2"), rx.cond(Garden.weak.length() > 0, rx.el.div(rx.foreach(Garden.weak, wchip), class_name="row"), rx.el.p(S.t["none_yet"], class_name="muted")), class_name="card"),
            rx.el.div(rx.el.h3(ph("hourglass-medium", 20), " ", S.t["risk"], class_name="h3 mb-2"), rx.cond(Garden.risk.length() > 0, rx.el.div(rx.foreach(Garden.risk, wchip), class_name="row"), rx.el.p(S.t["none_yet"], class_name="muted")), class_name="card"),
            class_name="grid-2 mt-2",
        ),
        rx.el.div(
            rx.el.h3(ph("sparkle", 20), " ", S.t["plan7"], class_name="h3 mb-2"),
            rx.el.button(ph("sparkle"), S.t["plan7_go"], class_name="btn", on_click=Garden.make_plan, disabled=Garden.plan_busy),
            busy(Garden.plan_busy), err_text(Garden.plan_err),
            rx.cond(Garden.plan_sum != "", rx.el.p(Garden.plan_sum, class_name="lead mt-2")),
            rx.el.div(rx.foreach(Garden.plan_days, lambda d: rx.el.div(rx.el.b(d["day"]), rx.el.div(d["focus"], class_name="muted"), rx.el.div(d["tasks"], style={"white_space": "pre-wrap", "margin_top": "6px", "font_size": "14.5px"}), class_name="card-flat")), class_name="grid-3 mt-2"),
            class_name="card mt-2",
        ),
    )
